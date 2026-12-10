package de.mathelogik.aiki;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.media.AudioDeviceInfo;
import android.media.AudioManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import androidx.webkit.WebViewAssetLoader;

import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import org.json.JSONObject;

import java.io.File;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.NetworkInterface;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class MainActivity extends Activity {
    private static final int MIC_REQUEST = 7;
    private static final int FILE_REQUEST = 8;
    private ValueCallback<Uri[]> fileCallback;
    private WebView web;
    private PyObject mobile;
    private PermissionRequest pendingPermission;
    private String[] pendingResources;
    private final ExecutorService pool = Executors.newFixedThreadPool(4);

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if (!Python.isStarted()) Python.start(new AndroidPlatform(this));
        mobile = Python.getInstance().getModule("mobile");
        mobile.callAttr("initialize", new File(getFilesDir(), "aiki").getAbsolutePath());

        final WebViewAssetLoader loader = new WebViewAssetLoader.Builder()
                .addPathHandler("/", new WebViewAssetLoader.AssetsPathHandler(this))
                .build();

        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setUseWideViewPort(true);
        s.setLoadWithOverviewMode(true);
        s.setTextZoom(100);
        s.setSupportZoom(false);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                return loader.shouldInterceptRequest(r.getUrl());
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                return !"appassets.androidplatform.net".equals(r.getUrl().getHost());
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (fileCallback != null) fileCallback.onReceiveValue(null);
                fileCallback = callback;
                try {
                    Intent pick = new Intent(Intent.ACTION_GET_CONTENT);
                    pick.addCategory(Intent.CATEGORY_OPENABLE);
                    pick.setType("image/*");
                    startActivityForResult(Intent.createChooser(pick, "Foto wählen"), FILE_REQUEST);
                    return true;
                } catch (Exception e) {
                    fileCallback = null;
                    return false;
                }
            }

            @Override
            public void onPermissionRequest(final PermissionRequest request) {
                runOnUiThread(() -> {
                    List<String> res = new ArrayList<>();
                    List<String> perms = new ArrayList<>();
                    for (String r : request.getResources()) {
                        if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(r)) { res.add(r); perms.add(Manifest.permission.RECORD_AUDIO); }
                        if (PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(r)) { res.add(r); perms.add(Manifest.permission.CAMERA); }
                    }
                    if (res.isEmpty()) { request.deny(); return; }
                    List<String> missing = new ArrayList<>();
                    for (String p : perms) if (checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) missing.add(p);
                    if (res.contains(PermissionRequest.RESOURCE_AUDIO_CAPTURE)) speakerOn();
                    if (missing.isEmpty()) {
                        request.grant(res.toArray(new String[0]));
                    } else {
                        pendingPermission = request;
                        pendingResources = res.toArray(new String[0]);
                        requestPermissions(missing.toArray(new String[0]), MIC_REQUEST);
                    }
                });
            }
        });
        web.addJavascriptInterface(new Bridge(), "Mathelogik");
        setContentView(web);
        if (state != null) web.restoreState(state);
        else web.loadUrl("https://appassets.androidplatform.net/index.html");
    }

    private void speakerOn() {
        try {
            AudioManager am = (AudioManager) getSystemService(AUDIO_SERVICE);
            am.setMode(AudioManager.MODE_IN_COMMUNICATION);
            if (Build.VERSION.SDK_INT >= 31) {
                for (AudioDeviceInfo d : am.getAvailableCommunicationDevices()) {
                    if (d.getType() == AudioDeviceInfo.TYPE_BUILTIN_SPEAKER) { am.setCommunicationDevice(d); break; }
                }
            } else {
                am.setSpeakerphoneOn(true);
            }
        } catch (Exception ignored) { }
    }

    private void speakerOff() {
        try {
            AudioManager am = (AudioManager) getSystemService(AUDIO_SERVICE);
            if (Build.VERSION.SDK_INT >= 31) am.clearCommunicationDevice();
            else am.setSpeakerphoneOn(false);
            am.setMode(AudioManager.MODE_NORMAL);
        } catch (Exception ignored) { }
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(code, permissions, results);
        if (code == MIC_REQUEST && pendingPermission != null) {
            List<String> ok = new ArrayList<>();
            for (String r : pendingResources) {
                String p = PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(r) ? Manifest.permission.CAMERA : Manifest.permission.RECORD_AUDIO;
                if (checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED) ok.add(r);
            }
            if (ok.isEmpty()) pendingPermission.deny();
            else pendingPermission.grant(ok.toArray(new String[0]));
            pendingPermission = null;
        }
    }

    @Override
    protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        if (code == FILE_REQUEST && fileCallback != null) {
            Uri[] uris = null;
            if (result == RESULT_OK && data != null && data.getData() != null) uris = new Uri[]{data.getData()};
            fileCallback.onReceiveValue(uris);
            fileCallback = null;
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    @Override
    public void onBackPressed() {
        web.evaluateJavascript("(window.__aikiBack && window.__aikiBack()) ? '1' : '0'", v -> {
            if (!"\"1\"".equals(v)) finish();
        });
    }

    @Override
    protected void onDestroy() {
        speakerOff();
        pool.shutdown();
        super.onDestroy();
    }

    public class Bridge {
        @JavascriptInterface
        public String request(String json) {
            return mobile.callAttr("request", json).toString();
        }

        @JavascriptInterface
        public void requestAsync(final int id, final String json) {
            pool.submit(() -> {
                String result;
                try {
                    result = mobile.callAttr("request", json).toString();
                } catch (Throwable t) {
                    result = "{\"ok\":false,\"error\":\"Interner Fehler in der App.\"}";
                }
                final String script = "window.__aikiDone(" + id + "," + JSONObject.quote(result) + ")";
                runOnUiThread(() -> web.evaluateJavascript(script, null));
            });
        }

        @JavascriptInterface
        public String teacherToken() {
            return mobile.callAttr("teacher_token").toString();
        }

        @JavascriptInterface
        public String students() {
            return mobile.callAttr("student_list").toString();
        }

        @JavascriptInterface
        public String onlineStatus() {
            return mobile.callAttr("online_status").toString();
        }

        @JavascriptInterface
        public String setOnline(String json) {
            return mobile.callAttr("configure", json).toString();
        }

        @JavascriptInterface
        public String lanInfo() {
            try {
                JSONObject o = new JSONObject(mobile.callAttr("lan_info").toString());
                org.json.JSONArray ips = new org.json.JSONArray();
                for (NetworkInterface ni : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                    String n = ni.getName() == null ? "" : ni.getName();
                    if (!ni.isUp() || ni.isLoopback() || n.startsWith("rmnet") || n.startsWith("ccmni") || n.startsWith("v4-") || n.startsWith("dummy") || n.startsWith("tun")) continue;
                    for (InetAddress a : Collections.list(ni.getInetAddresses())) {
                        if (a instanceof Inet4Address && !a.isLoopbackAddress()) ips.put(a.getHostAddress());
                    }
                }
                o.put("ips", ips);
                return o.toString();
            } catch (Exception e) {
                return "{\"ips\":[]}";
            }
        }

        @JavascriptInterface
        public String testOnline() {
            return mobile.callAttr("test_online").toString();
        }

        @JavascriptInterface
        public String connect(String json) {
            return mobile.callAttr("connect", json).toString();
        }

        @JavascriptInterface
        public String remoteHello() {
            return mobile.callAttr("remote_hello").toString();
        }
    }
}
