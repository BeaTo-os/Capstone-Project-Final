import "attachment_picker_io.dart" if (dart.library.js_interop) "attachment_picker_web.dart" as impl;
import "picked_attachment.dart";

export "picked_attachment.dart";

Future<PickedAttachment?> pickAttachmentFile({List<String> extensions = const []}) {
  return impl.pickAttachmentFile(extensions: extensions);
}
