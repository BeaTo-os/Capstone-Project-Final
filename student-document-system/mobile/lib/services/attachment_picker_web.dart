import "dart:async";
import "dart:js_interop";

import "package:web/web.dart" as web;

import "picked_attachment.dart";

Future<PickedAttachment?> pickAttachmentFile({List<String> extensions = const []}) async {
  final input = web.HTMLInputElement()
    ..type = "file"
    ..multiple = false
    ..accept = _accept(extensions);
  input.style
    ..display = "block"
    ..position = "fixed"
    ..left = "0"
    ..top = "0"
    ..width = "1px"
    ..height = "1px"
    ..opacity = "0"
    ..pointerEvents = "none";
  web.document.body!.append(input);

  final completer = Completer<PickedAttachment?>();

  void finish(PickedAttachment? value) {
    if (!completer.isCompleted) {
      completer.complete(value);
    }
    input.remove();
  }

  input.addEventListener(
    "change",
    (web.Event event) {
      final files = input.files;
      final file = files != null && files.length > 0 ? files.item(0) : null;
      if (file == null) {
        finish(null);
        return;
      }
      final reader = web.FileReader();
      reader.addEventListener(
        "loadend",
        (web.Event _) {
          final result = reader.result;
          if (result == null) {
            finish(null);
            return;
          }
          final bytes = (result as JSArrayBuffer).toDart.asUint8List();
          final name = file.name;
          final ext = name.contains(".") ? name.split(".").last.toLowerCase() : null;
          finish(PickedAttachment(name: name, bytes: bytes, extension: ext));
        }.toJS,
      );
      reader.readAsArrayBuffer(file);
    }.toJS,
  );
  input.addEventListener(
    "cancel",
    (web.Event event) {
      finish(null);
    }.toJS,
  );

  input.click();
  return completer.future;
}

String _accept(List<String> extensions) {
  final items = extensions.isEmpty ? const ["pdf", "jpg", "jpeg", "png"] : extensions;
  return items.map((ext) => ".${ext.replaceAll(".", "")}").join(",");
}
