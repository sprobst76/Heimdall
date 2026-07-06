import 'package:flutter/material.dart';
import '../services/api_service.dart';

class AuthProvider extends ChangeNotifier {
  final ApiService _api;
  bool _isLoggedIn = false;
  String? _childId;
  String? _familyId;
  String? _childName;

  AuthProvider(this._api);

  bool get isLoggedIn => _isLoggedIn;
  String? get childId => _childId;
  String? get familyId => _familyId;
  String? get childName => _childName;

  Future<void> checkAuth() async {
    _isLoggedIn = await _api.isLoggedIn();
    if (_isLoggedIn) {
      // Resuming a session (not a fresh login) — child/family info isn't
      // known yet, but agent configuration and several screens need it.
      try {
        final me = await _api.getMe();
        _childId = me['id'];
        _familyId = me['family_id'];
        _childName = me['name'];
      } catch (e) {
        _isLoggedIn = false;
      }
    }
    notifyListeners();
  }

  Future<bool> login(String email, String password) async {
    try {
      final data = await _api.login(email, password);
      _isLoggedIn = true;
      // Setze Kind-Info falls im Response enthalten (z.B. Demo-Modus)
      if (data.containsKey('child_id')) {
        _childId = data['child_id'];
        _familyId = data['family_id'];
        _childName = data['name'];
      }
      notifyListeners();
      return true;
    } catch (e) {
      _isLoggedIn = false;
      notifyListeners();
      return false;
    }
  }

  Future<bool> loginWithPin(String childName, String familyName, String pin) async {
    try {
      await _api.loginWithPin(childName, familyName, pin);
      _isLoggedIn = true;
      // Fetch user info to get child_id/family_id/name
      final me = await _api.getMe();
      _childId = me['id'];
      _familyId = me['family_id'];
      _childName = me['name'];
      notifyListeners();
      return true;
    } catch (e) {
      _isLoggedIn = false;
      notifyListeners();
      return false;
    }
  }

  void setChildInfo(String childId, String familyId, String name) {
    _childId = childId;
    _familyId = familyId;
    _childName = name;
    notifyListeners();
  }

  Future<void> logout() async {
    await _api.logout();
    _isLoggedIn = false;
    _childId = null;
    _familyId = null;
    _childName = null;
    notifyListeners();
  }
}
