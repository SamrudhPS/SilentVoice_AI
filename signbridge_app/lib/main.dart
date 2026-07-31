import 'dart:async';
import 'dart:convert';
import 'dart:io' show Platform;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:speech_to_text/speech_to_text.dart' as stt;
import 'package:webview_flutter/webview_flutter.dart';
import 'package:webview_flutter_android/webview_flutter_android.dart';

/// Bundled React app via WebViewAssetLoader (secure context, not file://).
const String kAppAssetsUrl =
    'https://appassets.androidplatform.net/assets/www/index.html';

/// Laptop LAN IP hosting the Python backend (demo). Override via --dart-define.
const String kDefaultApiBase = String.fromEnvironment(
  'SIGNBRIDGE_API',
  defaultValue: 'http://172.20.10.2:8000',
);

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const SignBridgeApp());
}

class SignBridgeApp extends StatelessWidget {
  const SignBridgeApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'SilentVoice_AI',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF5EECC0),
          brightness: Brightness.dark,
        ),
        useMaterial3: true,
      ),
      home: const PermissionGate(),
    );
  }
}

/// Requests camera + mic at the app level BEFORE any WebView is created.
class PermissionGate extends StatefulWidget {
  const PermissionGate({super.key});

  @override
  State<PermissionGate> createState() => _PermissionGateState();
}

class _PermissionGateState extends State<PermissionGate> {
  bool _checking = true;
  bool _ready = false;
  String _message = 'Requesting camera and microphone…';

  @override
  void initState() {
    super.initState();
    _requestPermissions();
  }

  Future<void> _requestPermissions() async {
    final statuses = await [
      Permission.camera,
      Permission.microphone,
    ].request();

    final cameraOk = statuses[Permission.camera]?.isGranted ?? false;
    final micOk = statuses[Permission.microphone]?.isGranted ?? false;

    if (!mounted) return;

    setState(() {
      _checking = false;
      _ready = cameraOk && micOk;
      if (_ready) {
        _message = 'Permissions granted';
      } else {
        final denied = <String>[
          if (!cameraOk) 'camera',
          if (!micOk) 'microphone',
        ].join(' + ');
        _message =
            'Permission denied for $denied.\n'
            'Open Settings to allow access, then tap Retry.';
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    if (_ready) {
      return const SignBridgeWebView();
    }

    return Scaffold(
      appBar: AppBar(title: const Text('SilentVoice_AI')),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              if (_checking) const CircularProgressIndicator(),
              if (!_checking)
                const Icon(Icons.warning_amber, size: 56, color: Colors.amber),
              const SizedBox(height: 20),
              Text(
                _message,
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.titleMedium,
              ),
              if (!_checking) ...[
                const SizedBox(height: 24),
                FilledButton(
                  onPressed: () {
                    setState(() {
                      _checking = true;
                      _message = 'Requesting camera and microphone…';
                    });
                    _requestPermissions();
                  },
                  child: const Text('Retry'),
                ),
                const SizedBox(height: 12),
                TextButton(
                  onPressed: openAppSettings,
                  child: const Text('Open app settings'),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class SignBridgeWebView extends StatefulWidget {
  const SignBridgeWebView({super.key});

  @override
  State<SignBridgeWebView> createState() => _SignBridgeWebViewState();
}

class _SignBridgeWebViewState extends State<SignBridgeWebView> {
  static const _assetLoaderChannel = MethodChannel('signbridge/asset_loader');

  WebViewController? _controller;
  var _loading = true;
  String? _error;

  final FlutterTts _tts = FlutterTts();
  final stt.SpeechToText _speech = stt.SpeechToText();
  var _speechReady = false;

  @override
  void initState() {
    super.initState();
    _bootstrap();
  }

  @override
  void dispose() {
    unawaited(_speech.stop());
    unawaited(_tts.stop());
    super.dispose();
  }

  Future<void> _initSpeechServices() async {
    try {
      await _tts.setLanguage('en-US');
      await _tts.setSpeechRate(0.5);
      await _tts.setVolume(1.0);
      await _tts.setPitch(1.0);
    } catch (_) {
      /* TTS still usable with defaults */
    }

    try {
      _speechReady = await _speech.initialize(
        onError: (error) {
          _pushJs(
            "window.SignBridgeNative && window.SignBridgeNative._onSpeechError && "
            "window.SignBridgeNative._onSpeechError(${jsonEncode(error.errorMsg)});",
          );
        },
        onStatus: (status) {
          if (status == 'done' || status == 'notListening') {
            _pushJs(
              "window.SignBridgeNative && window.SignBridgeNative._onSpeechEnded && "
              "window.SignBridgeNative._onSpeechEnded();",
            );
          }
        },
      );
    } catch (_) {
      _speechReady = false;
    }
  }

  void _pushJs(String source) {
    final c = _controller;
    if (c == null) return;
    unawaited(c.runJavaScript(source));
  }

  Future<void> _handleBridgeMessage(JavaScriptMessage message) async {
    Map<String, dynamic> data;
    try {
      final decoded = jsonDecode(message.message);
      if (decoded is! Map) return;
      data = Map<String, dynamic>.from(decoded);
    } catch (_) {
      return;
    }

    final action = data['action'] as String? ?? '';
    switch (action) {
      case 'speak':
        final text = (data['text'] as String?)?.trim() ?? '';
        if (text.isEmpty) return;
        try {
          await _tts.stop();
          await _tts.speak(text);
        } catch (e) {
          _pushJs(
            "window.SignBridgeNative && window.SignBridgeNative._onSpeechError && "
            "window.SignBridgeNative._onSpeechError(${jsonEncode('TTS failed: $e')});",
          );
        }
      case 'stopSpeaking':
        await _tts.stop();
      case 'startListening':
        if (!_speechReady) {
          await _initSpeechServices();
        }
        if (!_speechReady) {
          _pushJs(
            "window.SignBridgeNative && window.SignBridgeNative._onSpeechError && "
            "window.SignBridgeNative._onSpeechError('Speech recognition unavailable');",
          );
          return;
        }
        await _speech.listen(
          onResult: (result) {
            final text = result.recognizedWords;
            if (result.finalResult) {
              _pushJs(
                "window.SignBridgeNative && window.SignBridgeNative._onSpeechFinal && "
                "window.SignBridgeNative._onSpeechFinal(${jsonEncode(text)});",
              );
            } else {
              _pushJs(
                "window.SignBridgeNative && window.SignBridgeNative._onSpeechPartial && "
                "window.SignBridgeNative._onSpeechPartial(${jsonEncode(text)});",
              );
            }
          },
          listenOptions: stt.SpeechListenOptions(
            listenMode: stt.ListenMode.dictation,
            cancelOnError: false,
            partialResults: true,
            listenFor: const Duration(minutes: 2),
            pauseFor: const Duration(seconds: 3),
          ),
        );
      case 'stopListening':
        await _speech.stop();
    }
  }

  Future<void> _injectNativeBridge() async {
    final api = jsonEncode(kDefaultApiBase);
    final script = '''
(function () {
  var apiBase = $api;
  try { localStorage.setItem('SIGNBRIDGE_API', apiBase); } catch (e) {}
  function post(action, extra) {
    try {
      SignBridgeBridge.postMessage(JSON.stringify(Object.assign({ action: action }, extra || {})));
    } catch (e) {}
  }
  window.SignBridgeNative = Object.assign(window.SignBridgeNative || {}, {
    platform: 'android',
    apiBase: apiBase,
    speak: function (text) { post('speak', { text: String(text || '') }); },
    stopSpeaking: function () { post('stopSpeaking'); },
    startListening: function () { post('startListening'); },
    stopListening: function () { post('stopListening'); }
  });
})();
''';
    await _controller?.runJavaScript(script);
  }

  Future<void> _bootstrap() async {
    await _initSpeechServices();

    final controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..addJavaScriptChannel(
        'SignBridgeBridge',
        onMessageReceived: _handleBridgeMessage,
      )
      ..setNavigationDelegate(
        NavigationDelegate(
          onPageFinished: (_) async {
            await _injectNativeBridge();
            if (mounted) setState(() => _loading = false);
          },
          onWebResourceError: (error) {
            if (error.isForMainFrame == true && mounted) {
              setState(() {
                _error = error.description;
                _loading = false;
              });
            }
          },
        ),
      );

    if (!kIsWeb && Platform.isAndroid) {
      await _configureAndroid(controller);
    }

    if (!mounted) return;
    setState(() => _controller = controller);
    WidgetsBinding.instance.addPostFrameCallback((_) => _attachLoaderAndLoad());
  }

  Future<void> _configureAndroid(WebViewController controller) async {
    final android = controller.platform as AndroidWebViewController;

    await android.setOnPlatformPermissionRequest((request) {
      request.grant();
    });

    // Demo-only: https origin calling http://<laptop-lan-ip>:8000.
    await android.setMixedContentMode(MixedContentMode.alwaysAllow);
    await android.setMediaPlaybackRequiresUserGesture(false);
  }

  Future<void> _attachLoaderAndLoad() async {
    final controller = _controller;
    if (controller == null) return;

    try {
      if (!kIsWeb && Platform.isAndroid) {
        final androidController =
            controller.platform as AndroidWebViewController;
        Object? attached;
        for (var attempt = 0; attempt < 10; attempt++) {
          try {
            attached = await _assetLoaderChannel.invokeMethod<Object?>(
              'attachAssetLoader',
              <String, Object>{'id': androidController.webViewIdentifier},
            );
            if (attached == true) break;
          } catch (_) {
            await Future<void>.delayed(const Duration(milliseconds: 50));
          }
        }
        if (attached != true) {
          throw StateError('WebViewAssetLoader failed to attach');
        }
      }

      await controller.loadRequest(Uri.parse(kAppAssetsUrl));
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = e.toString();
          _loading = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final controller = _controller;

    return Scaffold(
      body: SafeArea(
        child: Stack(
          children: [
            if (controller != null) WebViewWidget(controller: controller),
            if (_loading || controller == null)
              const ColoredBox(
                color: Color(0xFF0F1216),
                child: Center(child: CircularProgressIndicator()),
              ),
            if (_error != null)
              ColoredBox(
                color: const Color(0xFF0F1216),
                child: Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Text(
                      'Failed to load SilentVoice_AI:\n$_error',
                      textAlign: TextAlign.center,
                      style: const TextStyle(color: Colors.white, fontSize: 16),
                    ),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}
