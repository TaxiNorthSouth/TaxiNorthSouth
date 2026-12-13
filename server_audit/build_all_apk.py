import os, subprocess

base = os.path.expanduser('~/apk_build')
for d in ('src/su/magasin/taxi', 'res/values', 'gen', 'obj'):
    os.makedirs(f'{base}/{d}', exist_ok=True)

jar = f'{base}/android.jar'
if not os.path.exists(jar) or os.path.getsize(jar) < 100000:
    fw = '/system/framework/framework.jar'
    subprocess.run(['d8', '--output', base, fw], check=False)
    subprocess.run(['cp', fw, jar], check=True)

manifest = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<manifest xmlns:android="http://' + 'https://android.com"\n'
    '    package="su.magasin.taxi" android:versionCode="1" android:versionName="1.0">\n'
    '    <uses-sdk android:minSdkVersion="24" android:targetSdkVersion="34" />\n'
    '    <uses-permission android:name="android.permission.INTERNET" />\n'
    '    <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />\n'
    '    <uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />\n'
    '    <application android:label="Такси Север-Юг" android:icon="@mipmap/ic_launcher"\n'
    '        android:usesCleartextTraffic="true" android:hardwareAccelerated="true">\n'
    '        <activity android:name=".MainActivity" android:exported="true"\n'
    '            android:theme="@android:style/Theme.NoTitleBar">\n'
    '            <intent-filter>\n'
    '                <action android:name="android.intent.action.MAIN" />\n'
    '                <category android:name="android.intent.category.LAUNCHER" />\n'
    '            </intent-filter>\n'
    '        </activity>\n'
    '    </application>\n'
    '</manifest>\n'
)
open(f'{base}/AndroidManifest.xml', 'w', encoding='utf-8').write(manifest)

java = (
    'package su.magasin.taxi;\n'
    'import android.Manifest;\nimport android.app.Activity;\nimport android.content.Intent;\n'
    'import android.content.pm.PackageManager;\nimport android.net.Uri;\nimport android.os.Build;\n'
    'import android.os.Bundle;\nimport android.webkit.*;\n'
    'public class MainActivity extends Activity {\n'
    '    private WebView wv;\n'
    '    @Override protected void onCreate(Bundle b) {\n'
    '        super.onCreate(b);\n'
    '        if (Build.VERSION.SDK_INT >= 23 && checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED) {\n'
    '            requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}, 1);\n'
    '        }\n'
    '        wv = new WebView(this);\n        setContentView(wv);\n'
    '        WebSettings s = wv.getSettings();\n'
    '        s.setJavaScriptEnabled(true);\n        s.setDomStorageEnabled(true);\n'
    '        s.setGeolocationEnabled(true);\n        s.setCacheMode(WebSettings.LOAD_NO_CACHE);\n'
    '        wv.clearCache(true);\n'
    '        wv.setWebChromeClient(new WebChromeClient() {\n'
    '            @Override public void onGeolocationPermissionsShowPrompt(String o, GeolocationPermissions.Callback cb) { cb.invoke(o, true, false); }\n'
    '        });\n'
    '        wv.setWebViewClient(new WebViewClient() {\n'
    '            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {\n'
    '                String u = r.getUrl().toString();\n'
    '                if (!u.startsWith("http")) { try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(u))); } catch (Exception ignored) {} return true; }\n'
    '                return false;\n'
    '            }\n'
    '        });\n'
    '        wv.loadUrl("https://" + "taxi.magasin.su/?app=1&t=" + System.currentTimeMillis());\n'
    '    }\n'
    '    @Override public void onBackPressed() { if (wv != null && wv.canGoBack()) wv.goBack(); else super.onBackPressed(); }\n'
    '}\n'
)
open(f'{base}/src/su/magasin/taxi/MainActivity.java', 'w', encoding='utf-8').write(java)
print("Исходники готовы!")
