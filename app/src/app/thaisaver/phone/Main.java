// Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
package app.thaisaver.phone;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.res.Configuration;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;
import android.provider.OpenableColumns;
import android.util.Base64;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.MimeTypeMap;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.Collections;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.json.JSONObject;

/** The web page of the project in a window of its own. Everything it asks for comes out of the app; there is no permission for the internet. */
public class Main extends Activity {
    static final String HOST = "app.thaisaver.invalid", HOME = "https://" + HOST + "/index.html";
    static final int PICK = 1, SAVE = 2, OLDEST = 123;  // the page needs light-dark() of Chromium 123

    private WebView web;
    private ValueCallback<Uri[]> chosen;
    private byte[] held;
    private volatile Uri incoming;
    private volatile String service = "";
    private boolean up;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        begin();
        take(getIntent());
    }

    private void begin() {
        up = false;
        try (InputStream in = getAssets().open("web/service.txt")) {
            byte[] b = new byte[300];
            int n = in.read(b);
            service = n > 0 ? new String(b, 0, n, "UTF-8").trim() : "";
        } catch (IOException e) {
            service = "";
        }
        web = new WebView(this);
        paint();
        setContentView(web);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(true);  // the file that the person picks
        WebView.setWebContentsDebuggingEnabled((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0);
        Matcher m = Pattern.compile("Chrome/(\\d+)").matcher(s.getUserAgentString());
        if (m.find() && Integer.parseInt(m.group(1)) < OLDEST) {
            new AlertDialog.Builder(this).setMessage("ตัวแสดงหน้าเว็บของเครื่องนี้เก่าเกินไป (รุ่น " + m.group(1) + ") เปิด Play Store แล้วอัปเดต Android System WebView กับ Chrome จากนั้นเปิดแอปนี้ใหม่").setPositiveButton("ปิด", null).show();
        }
        web.addJavascriptInterface(new Phone(), "phone");
        web.setWebViewClient(new Inside());
        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> done, FileChooserParams p) {
                if (chosen != null) chosen.onReceiveValue(null);
                chosen = done;
                // any kind: many phones call a .csv text/plain or nothing at all. The page looks at the name.
                Intent i = new Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
                try {
                    startActivityForResult(i, PICK);
                } catch (ActivityNotFoundException e) {
                    chosen = null;
                    return false;
                }
                return true;
            }
        });
        web.loadUrl(HOME);
    }

    @Override protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        take(i);
    }

    /** A file that another app opens with this one, or shares to it. */
    private void take(Intent i) {
        if (i == null || (i.getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) != 0) return;
        Uri u = Intent.ACTION_VIEW.equals(i.getAction()) ? i.getData() : Intent.ACTION_SEND.equals(i.getAction()) ? (Uri) i.getParcelableExtra(Intent.EXTRA_STREAM) : null;
        if (u == null || !"content".equals(u.getScheme()) || (getPackageName() + ".out").equals(u.getAuthority())) return;
        incoming = u;
        if (up) tell();
    }

    private void tell() {
        if (incoming != null) js("phoneFile(" + JSONObject.quote(name(incoming)) + ")");
    }

    private String name(Uri u) {
        String n = null;
        try (Cursor c = getContentResolver().query(u, new String[] {OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (c != null && c.moveToFirst()) n = c.getString(0);
        } catch (RuntimeException e) {
            // a name is not needed to read it
        }
        if (n == null || n.isEmpty()) n = "ไฟล์";
        if (!n.matches(".*\\.[A-Za-z]{3,4}")) {
            String type = getContentResolver().getType(u), end = type == null ? null : type.contains("comma") ? "csv" : MimeTypeMap.getSingleton().getExtensionFromMimeType(type);
            if (end != null) n += "." + end;
        }
        return n;
    }

    // No lambdas: the dx of Ubuntu leaves them as they are, and Android refuses them only when they are reached.
    private void js(final String code) {
        runOnUiThread(new Runnable() {
            @Override public void run() { if (web != null) web.evaluateJavascript(code, null); }
        });
    }

    @Override protected void onActivityResult(int what, int how, Intent data) {
        final Uri u = how == RESULT_OK && data != null ? data.getData() : null;
        if (what == PICK && chosen != null) {
            chosen.onReceiveValue(u == null ? null : new Uri[] {u});
            chosen = null;
        } else if (what == SAVE) {
            final byte[] b = held;
            held = null;
            if (u == null || b == null) { js("phoneSaved('ยังไม่ได้บันทึก')"); return; }
            new Thread() { @Override public void run() {
                try (OutputStream o = getContentResolver().openOutputStream(u, "w")) {
                    o.write(b);
                } catch (IOException | RuntimeException e) {
                    js("phoneSaved('บันทึกไม่สำเร็จ ลองเลือกที่เก็บอื่น')");
                    return;
                }
                js("phoneSaved('')");
            } }.start();
        }
    }

    @Override public void onBackPressed() {
        if (!up) { moveTaskToBack(true); return; }
        web.evaluateJavascript("phoneBack()", new ValueCallback<String>() {
            @Override public void onReceiveValue(String r) { if (!"true".equals(r)) moveTaskToBack(true); }  // the answers stay
        });
    }

    private android.content.SharedPreferences kept() { return getSharedPreferences("look", 0); }

    private boolean dark() {  // light, unless the person wants it as the phone is
        return kept().getBoolean("follow", false) && (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
    }

    private void paint() {
        int ground = dark() ? 0xff111613 : 0xfffafaf6;
        getWindow().getDecorView().setBackgroundColor(ground);
        getWindow().setStatusBarColor(ground);
        getWindow().getDecorView().setSystemUiVisibility(dark() ? 0 : View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);
        web.setBackgroundColor(ground);
    }

    @Override public void onConfigurationChanged(Configuration c) {  // the phone goes dark in the evening: the answers stay
        super.onConfigurationChanged(c);
        paint();
        js("phoneDark(" + dark() + ")");
    }

    @Override protected void onDestroy() {
        if (web != null) { web.destroy(); web = null; }
        super.onDestroy();
    }

    /** What the page may ask of the phone. */
    private class Phone {
        @JavascriptInterface public boolean dark() { return Main.this.dark(); }

        @JavascriptInterface public void follow(final boolean on) {
            if (kept().getBoolean("follow", false) == on) return;
            kept().edit().putBoolean("follow", on).apply();
            runOnUiThread(new Runnable() { @Override public void run() { paint(); js("phoneDark(" + dark() + ")"); } });
        }

        @JavascriptInterface public void ready() {
            runOnUiThread(new Runnable() { @Override public void run() { up = true; tell(); } });
        }

        /** A page of our own repository, in the browser of the phone: where a newer app is. */
        @JavascriptInterface public void out(final String url) {
            if (!url.startsWith("https://github.com/bunnawich4725-hub/thai-saver/") || url.contains("..")) return;
            runOnUiThread(new Runnable() { @Override public void run() {
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
                } catch (ActivityNotFoundException e) {
                    // no browser on this phone
                }
            } });
        }

        @JavascriptInterface public void copy(final String text) {
            runOnUiThread(new Runnable() { @Override public void run() { ((ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("", text)); } });
        }

        @JavascriptInterface public void save(final String name, final String type, String base64) {
            held = Base64.decode(base64, Base64.DEFAULT);
            runOnUiThread(new Runnable() { @Override public void run() {
                try {
                    startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(type).putExtra(Intent.EXTRA_TITLE, name), SAVE);
                } catch (ActivityNotFoundException e) {
                    held = null;
                    js("phoneSaved('เครื่องนี้ไม่มีแอปไฟล์ ลองใช้ปุ่มแชร์แทน')");
                }
            } });
        }

        @JavascriptInterface public void share(String name, String type, String base64) {
            File to = Out.folder(Main.this);
            to.mkdirs();
            for (File f : to.listFiles()) f.delete();
            File f = new File(to, new File(name).getName());
            try (FileOutputStream o = new FileOutputStream(f)) {
                o.write(Base64.decode(base64, Base64.DEFAULT));
            } catch (IOException e) {
                js("phoneSaved('แชร์ไม่สำเร็จ ที่เก็บในเครื่องอาจเต็ม')");
                return;
            }
            Uri u = new Uri.Builder().scheme("content").authority(getPackageName() + ".out").appendPath(f.getName()).build();
            final Intent i = new Intent(Intent.ACTION_SEND).setType(type).putExtra(Intent.EXTRA_STREAM, u).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            i.setClipData(ClipData.newRawUri("", u));
            runOnUiThread(new Runnable() { @Override public void run() { startActivity(Intent.createChooser(i, null)); } });
            js("phoneSaved('')");
        }
    }

    /** Answers every request of the page out of the app. */
    private class Inside extends WebViewClient {
        @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest q) {
            Uri u = q.getUrl();
            if ("blob".equals(u.getScheme()) || "data".equals(u.getScheme())) return null;
            if (service.length() > 0 && u.toString().startsWith(service + "/v1/") && !u.toString().contains("..")) return null;  // the one address outside that the page may ask
            if (HOST.equals(u.getHost())) {
                String path = u.getPath().substring(1);
                try {
                    if (path.equals("incoming")) {
                        Uri in = incoming;
                        incoming = null;
                        if (in != null) return ok("application/octet-stream", getContentResolver().openInputStream(in));
                    } else {
                        return ok(type(path), getAssets().open("web/" + path));
                    }
                } catch (IOException | RuntimeException e) {
                    // told as not found
                }
            }
            return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", Collections.<String, String>emptyMap(), new ByteArrayInputStream(new byte[0]));
        }

        private WebResourceResponse ok(String type, InputStream in) {
            return new WebResourceResponse(type, type.startsWith("text/") || type.endsWith("json") ? "utf-8" : null, 200, "OK", Collections.singletonMap("Cache-Control", "no-store"), in);
        }

        private String type(String path) {
            String end = path.substring(path.lastIndexOf('.') + 1).toLowerCase(Locale.ROOT);
            switch (end) {
                case "html": return "text/html";
                case "js": return "text/javascript";
                case "json": return "application/json";
                case "wasm": return "application/wasm";
                case "css": return "text/css";
                case "woff2": return "font/woff2";
                default: return "text/plain";
            }
        }

        public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest q) {
            return !HOST.equals(q.getUrl().getHost());  // the page leads nowhere else
        }

        /** The page ran out of memory and was stopped by the phone: begin again and say why, instead of closing. */
        public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
            if (v == web) {
                setContentView(new View(Main.this));
                chosen = null;
                web.destroy();
                begin();
                new AlertDialog.Builder(Main.this).setMessage("หน่วยความจำของเครื่องไม่พอสำหรับงานเมื่อครู่ แอปจึงเริ่มใหม่ ลองปิดแอปอื่น หรือแบ่งไฟล์ให้เล็กลง").setPositiveButton("ตกลง", null).show();
            }
            return true;
        }
    }
}
