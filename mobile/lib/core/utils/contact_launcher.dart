import 'package:url_launcher/url_launcher.dart';

class ContactLauncher {
  const ContactLauncher._();

  static String _digitsOnly(String phone) {
    return phone.replaceAll(RegExp(r'[^\d]'), '');
  }

  static Future<bool> callPhone(String phone) async {
    final uri = Uri(scheme: 'tel', path: phone.trim());
    return launchUrl(uri, mode: LaunchMode.externalApplication);
  }

  static Future<bool> openWhatsApp(String phone, {String? prefillText}) async {
    var digits = _digitsOnly(phone);
    if (digits.length == 10) {
      digits = '91$digits';
    }
    final query = (prefillText != null && prefillText.trim().isNotEmpty)
        ? {'text': prefillText.trim()}
        : null;
    final uri = Uri.https('wa.me', '/$digits', query);
    return launchUrl(uri, mode: LaunchMode.externalApplication);
  }
}
