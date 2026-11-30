import "package:file_picker/file_picker.dart";

import "picked_attachment.dart";

Future<PickedAttachment?> pickAttachmentFile({List<String> extensions = const []}) async {
  final allowed = extensions.isEmpty ? const ["pdf", "jpg", "jpeg", "png"] : extensions;
  final result = await FilePicker.platform.pickFiles(
    withData: true,
    type: FileType.custom,
    allowedExtensions: allowed,
  );
  if (result == null || result.files.isEmpty) {
    return null;
  }
  final file = result.files.single;
  final bytes = file.bytes;
  if (bytes == null || bytes.isEmpty) {
    throw Exception("Could not read that file. Try another PDF, JPG, or PNG.");
  }
  return PickedAttachment(
    name: file.name,
    bytes: bytes,
    extension: file.extension?.toLowerCase(),
  );
}
