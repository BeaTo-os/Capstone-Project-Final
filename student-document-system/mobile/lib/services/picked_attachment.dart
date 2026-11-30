class PickedAttachment {
  const PickedAttachment({
    required this.name,
    required this.bytes,
    this.extension,
  });

  final String name;
  final List<int> bytes;
  final String? extension;
}
