import "open_link_stub.dart" if (dart.library.html) "open_link_web.dart" as impl;

void openLink(String url) => impl.openLink(url);
