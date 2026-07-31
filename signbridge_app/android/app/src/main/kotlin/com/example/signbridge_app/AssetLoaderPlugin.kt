package com.example.signbridge_app

import android.graphics.Bitmap
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.webkit.WebViewAssetLoader
import io.flutter.embedding.engine.plugins.FlutterPlugin
import io.flutter.plugin.common.MethodCall
import io.flutter.plugin.common.MethodChannel
import io.flutter.plugins.webviewflutter.WebViewFlutterAndroidExternalApi

/**
 * Hooks androidx WebViewAssetLoader onto the Flutter WebView so bundled www/
 * is served from https://appassets.androidplatform.net/assets/... (secure context).
 */
class AssetLoaderPlugin : FlutterPlugin, MethodChannel.MethodCallHandler {
    private var binding: FlutterPlugin.FlutterPluginBinding? = null
    private var channel: MethodChannel? = null

    override fun onAttachedToEngine(binding: FlutterPlugin.FlutterPluginBinding) {
        this.binding = binding
        channel = MethodChannel(binding.binaryMessenger, CHANNEL).also {
            it.setMethodCallHandler(this)
        }
    }

    override fun onDetachedFromEngine(binding: FlutterPlugin.FlutterPluginBinding) {
        channel?.setMethodCallHandler(null)
        channel = null
        this.binding = null
    }

    override fun onMethodCall(call: MethodCall, result: MethodChannel.Result) {
        if (call.method != "attachAssetLoader") {
            result.notImplemented()
            return
        }

        val pluginBinding = binding
        if (pluginBinding == null) {
            result.error("no_binding", "Flutter plugin binding missing", null)
            return
        }

        val idNumber = call.argument<Number>("id")
        if (idNumber == null) {
            result.error("bad_args", "Missing webView id", null)
            return
        }

        val webView = WebViewFlutterAndroidExternalApi.getWebView(
            pluginBinding,
            idNumber.toLong(),
        )
        if (webView == null) {
            result.error("no_webview", "WebView not found for id $idNumber", null)
            return
        }

        // Map https://appassets.androidplatform.net/assets/* → android assets/*
        val assetLoader = WebViewAssetLoader.Builder()
            .addPathHandler("/assets/", WebViewAssetLoader.AssetsPathHandler(pluginBinding.applicationContext))
            .build()

        val originalClient = webView.webViewClient
        webView.webViewClient = AssetLoaderClient(assetLoader, originalClient)
        result.success(true)
    }

    companion object {
        const val CHANNEL = "signbridge/asset_loader"
    }
}

/**
 * Tries AssetLoader first, then forwards to Flutter's existing WebViewClient
 * so navigation / page callbacks keep working.
 */
private class AssetLoaderClient(
    private val assetLoader: WebViewAssetLoader,
    private val delegate: WebViewClient,
) : WebViewClient() {
    override fun shouldInterceptRequest(
        view: WebView,
        request: WebResourceRequest,
    ): WebResourceResponse? {
        return assetLoader.shouldInterceptRequest(request.url)
            ?: delegate.shouldInterceptRequest(view, request)
    }

    override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
        return delegate.shouldOverrideUrlLoading(view, request)
    }

    override fun onPageStarted(view: WebView, url: String?, favicon: Bitmap?) {
        delegate.onPageStarted(view, url, favicon)
    }

    override fun onPageFinished(view: WebView, url: String?) {
        delegate.onPageFinished(view, url)
    }
}
