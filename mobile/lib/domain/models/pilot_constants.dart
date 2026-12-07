enum UserRoleMode {
  customer('customer', 'Customer Mode'),
  professional('professional', 'Professional Mode');

  const UserRoleMode(this.apiValue, this.label);
  final String apiValue;
  final String label;

  static UserRoleMode fromApi(String? value) {
    return value == 'professional' ? UserRoleMode.professional : UserRoleMode.customer;
  }
}

enum ServiceCategory {
  electrician('electrician', 'Electrician', 'Switches, MCB, fans, wiring & inverter'),
  plumber('plumber', 'Plumber', 'Pipe leaks, taps, sink, toilet & motor');

  const ServiceCategory(this.apiValue, this.label, this.subtitle);
  final String apiValue;
  final String label;
  final String subtitle;

  static ServiceCategory fromApi(String value) {
    return ServiceCategory.values.firstWhere(
      (c) => c.apiValue == value,
      orElse: () => ServiceCategory.electrician,
    );
  }
}

enum PincodeCluster {
  bistupurSakchi('831001', '831001 — Bistupur & Sakchi'),
  kadmaSonari('831005', '831005 — Kadma & Sonari');

  const PincodeCluster(this.code, this.label);
  final String code;
  final String label;

  static PincodeCluster fromCode(String? code) {
    return PincodeCluster.values.firstWhere(
      (p) => p.code == code,
      orElse: () => PincodeCluster.bistupurSakchi,
    );
  }
}
