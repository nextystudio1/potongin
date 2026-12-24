package com.potongin.app

import android.app.Activity
import android.app.AlertDialog
import android.app.DownloadManager
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.Environment
import android.webkit.*
import android.widget.EditText
import android.widget.Toast

class MainActivity : Activity() {
    private lateinit var web: WebView
    private var pilihFile: ValueCallback<Array<Uri>>? = null
    private val prefs by lazy { getSharedPreferences("potongin", MODE_PRIVATE) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        web = WebView(this)
        setContentView(web)
        web.settings.javaScriptEnabled = true
        web.webViewClient = object : WebViewClient() {
            override fun onReceivedError(v: WebView, r: WebResourceRequest, e: WebResourceError) {
                if (r.isForMainFrame) tanyaAlamat()
            }
        }
        web.webChromeClient = object : WebChromeClient() {
            override fun onShowFileChooser(v: WebView, cb: ValueCallback<Array<Uri>>,
                                           p: FileChooserParams): Boolean {
                pilihFile?.onReceiveValue(null)
                pilihFile = cb
                startActivityForResult(p.createIntent(), 1)
                return true
            }
        }
        web.setDownloadListener { url, _, _, _, _ ->
            val minta = DownloadManager.Request(Uri.parse(url))
                .setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS,
                    "potongin-${System.currentTimeMillis()}.mp4")
                .setNotificationVisibility(
                    DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
            (getSystemService(DOWNLOAD_SERVICE) as DownloadManager).enqueue(minta)
            Toast.makeText(this, "Mengunduh klip", Toast.LENGTH_SHORT).show()
        }
        val alamat = prefs.getString("alamat", null)
        if (alamat == null) tanyaAlamat() else web.loadUrl(alamat)
    }

    private fun tanyaAlamat() {
        val input = EditText(this)
        input.setText(prefs.getString("alamat", "http://192.168.1.10:5000"))
        AlertDialog.Builder(this)
            .setTitle("Alamat server")
            .setView(input)
            .setPositiveButton("Sambungkan") { _, _ ->
                var alamat = input.text.toString().trim()
                if (!alamat.startsWith("http")) alamat = "http://$alamat"
                prefs.edit().putString("alamat", alamat).apply()
                web.loadUrl(alamat)
            }
            .show()
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        if (requestCode == 1) {
            pilihFile?.onReceiveValue(
                WebChromeClient.FileChooserParams.parseResult(resultCode, data))
            pilihFile = null
        }
    }
}
