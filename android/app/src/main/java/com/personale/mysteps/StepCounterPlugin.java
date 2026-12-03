package com.personale.mysteps;

import android.Manifest;
import android.content.Context;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.os.Handler;
import android.os.Looper;

import com.getcapacitor.JSObject;
import com.getcapacitor.PermissionState;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;

import java.util.ArrayList;
import java.util.List;

/**
 * Exposes the hardware step counter (cumulative steps since device boot).
 * JS computes deltas, so counting survives the app being closed (not a reboot).
 */
@CapacitorPlugin(
    name = "StepCounter",
    permissions = { @Permission(alias = "activity", strings = { Manifest.permission.ACTIVITY_RECOGNITION }) }
)
public class StepCounterPlugin extends Plugin implements SensorEventListener {

    private SensorManager sensorManager;
    private Sensor stepSensor;
    private boolean wantListening = false;
    private boolean registered = false;
    private Float lastValue = null;
    private final List<PluginCall> waiting = new ArrayList<>();
    private final Handler handler = new Handler(Looper.getMainLooper());

    @PluginMethod
    public void start(PluginCall call) {
        if (getPermissionState("activity") != PermissionState.GRANTED) {
            requestPermissionForAlias("activity", call, "permissionCallback");
            return;
        }
        doStart(call);
    }

    @PermissionCallback
    private void permissionCallback(PluginCall call) {
        if (getPermissionState("activity") == PermissionState.GRANTED) {
            doStart(call);
        } else {
            call.reject("Permesso 'Attività fisica' negato. Abilitalo dalle impostazioni dell'app.");
        }
    }

    private void doStart(PluginCall call) {
        sensorManager = (SensorManager) getContext().getSystemService(Context.SENSOR_SERVICE);
        stepSensor = sensorManager.getDefaultSensor(Sensor.TYPE_STEP_COUNTER);
        if (stepSensor == null) {
            call.reject("Questo telefono non ha il sensore contapassi.");
            return;
        }
        wantListening = true;
        register();
        call.resolve();
    }

    /** Resolves with the latest sensor total, waiting up to 5s for the first reading. */
    @PluginMethod
    public void getTotal(final PluginCall call) {
        if (lastValue != null) {
            JSObject ret = new JSObject();
            ret.put("value", lastValue);
            call.resolve(ret);
            return;
        }
        if (!wantListening) {
            call.reject("Contapassi non avviato.");
            return;
        }
        waiting.add(call);
        handler.postDelayed(() -> {
            if (waiting.remove(call)) {
                call.reject("Il sensore non ha risposto: fai qualche passo e riprova.");
            }
        }, 5000);
    }

    @PluginMethod
    public void status(PluginCall call) {
        JSObject ret = new JSObject();
        ret.put("permission", getPermissionState("activity").toString());
        ret.put("sensor", stepSensor != null);
        ret.put("registered", registered);
        if (lastValue != null) ret.put("value", lastValue);
        call.resolve(ret);
    }

    /** Re-registers the sensor listener (self-heal when events stop arriving). */
    @PluginMethod
    public void restart(PluginCall call) {
        if (!wantListening) { call.reject("Contapassi non avviato."); return; }
        unregister();
        register();
        if (registered) sensorManager.flush(this);
        call.resolve();
    }

    @PluginMethod
    public void stop(PluginCall call) {
        wantListening = false;
        unregister();
        call.resolve();
    }

    private void register() {
        if (registered || sensorManager == null || stepSensor == null) return;
        registered = sensorManager.registerListener(this, stepSensor, SensorManager.SENSOR_DELAY_UI);
    }

    private void unregister() {
        if (!registered) return;
        sensorManager.unregisterListener(this);
        registered = false;
    }

    /**
     * Keep listening while paused: on many devices TYPE_STEP_COUNTER emits only when a step
     * happens (no event on registration), so unregistering on pause left the app with a stale
     * total after every resume until the user walked with the app on screen.
     * The step counter is a low-power hardware sensor; batched events arrive when the CPU wakes.
     */
    @Override
    protected void handleOnResume() {
        if (!wantListening) return;
        // force a fresh registration: after a long night in background some OEMs (ColorOS/realme)
        // leave the old listener connected but silent, so the app never got new values
        unregister();
        register();
        if (registered) sensorManager.flush(this); // deliver batched events right away
    }

    @Override
    public void onSensorChanged(SensorEvent event) {
        lastValue = event.values[0];
        JSObject ret = new JSObject();
        ret.put("value", lastValue);
        if (!waiting.isEmpty()) {
            List<PluginCall> calls = new ArrayList<>(waiting);
            waiting.clear();
            for (PluginCall c : calls) c.resolve(ret);
        }
        notifyListeners("steps", ret);
    }

    @Override
    public void onAccuracyChanged(Sensor sensor, int accuracy) {}
}
