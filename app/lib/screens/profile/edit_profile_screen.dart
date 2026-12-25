import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/constants/app_colors.dart';
import '../../providers/auth_provider.dart';
import '../../services/banking_service.dart';
import '../../widgets/custom_button.dart';
import '../../widgets/custom_text_field.dart';

class EditProfileScreen extends StatefulWidget {
  const EditProfileScreen({super.key});

  @override
  State<EditProfileScreen> createState() => _EditProfileScreenState();
}

class _EditProfileScreenState extends State<EditProfileScreen> {
  final _formKey = GlobalKey<FormState>();
  late final TextEditingController _fullNameController;
  late final TextEditingController _emailController;
  final _otpController = TextEditingController();
  String? _emailChallengeId;
  bool _sendingEmailCode = false;
  bool _confirmingEmail = false;
  bool _isLoading = false;

  @override
  void initState() {
    super.initState();
    _fullNameController = TextEditingController(
      text: context.read<AuthProvider>().currentUser?.fullName ?? '',
    );
    _emailController = TextEditingController(
      text: context.read<AuthProvider>().currentUser?.email ?? '',
    );
  }

  @override
  void dispose() {
    _fullNameController.dispose();
    _emailController.dispose();
    _otpController.dispose();
    super.dispose();
  }

  Future<void> _requestEmailCode() async {
    final email = _emailController.text.trim();
    if (email.isEmpty || !email.contains('@')) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Vui lòng nhập email hợp lệ.')),
      );
      return;
    }
    setState(() => _sendingEmailCode = true);
    try {
      _emailChallengeId = await BankingService.requestEmailChange(email);
      _otpController.clear();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Đã gửi OTP đến email mới.')),
      );
      setState(() {});
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(error.toString()), backgroundColor: AppColors.error),
      );
    } finally {
      if (mounted) setState(() => _sendingEmailCode = false);
    }
  }

  Future<void> _confirmEmailChange() async {
    final challengeId = _emailChallengeId;
    if (challengeId == null || !RegExp(r'^\d{6}$').hasMatch(_otpController.text)) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Nhập mã OTP gồm 6 chữ số.')),
      );
      return;
    }
    setState(() => _confirmingEmail = true);
    try {
      await context.read<AuthProvider>().confirmEmailChange(
            challengeId: challengeId,
            code: _otpController.text,
          );
      if (!mounted) return;
      _emailChallengeId = null;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Đã xác minh và cập nhật email.')),
      );
      setState(() {});
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(error.toString()), backgroundColor: AppColors.error),
      );
    } finally {
      if (mounted) setState(() => _confirmingEmail = false);
    }
  }

  Future<void> _save() async {
    if (!_formKey.currentState!.validate()) return;
    final fullName = _fullNameController.text.trim().replaceAll(RegExp(r'\s+'), ' ');
    setState(() => _isLoading = true);
    try {
      await context.read<AuthProvider>().updateProfile(fullName);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Đã cập nhật hồ sơ cá nhân.')),
      );
      Navigator.pop(context);
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(error.toString()),
          backgroundColor: AppColors.error,
        ),
      );
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final user = context.watch<AuthProvider>().currentUser;
    return Scaffold(
      appBar: AppBar(title: const Text('Chỉnh sửa hồ sơ')),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Form(
            key: _formKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text(
                  'Thông tin cá nhân',
                  style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
                ),
                const SizedBox(height: 8),
                const Text(
                  'Email được thay đổi sau khi xác minh OTP gửi đến địa chỉ mới. Số điện thoại hiện chỉ xem được.',
                  style: TextStyle(color: AppColors.textSecondary),
                ),
                const SizedBox(height: 24),
                CustomTextField(
                  controller: _fullNameController,
                  label: 'Họ và tên',
                  hint: 'Nhập họ và tên',
                  prefixIcon: Icons.person_outline,
                  validator: (value) {
                    final normalized = value?.trim().replaceAll(RegExp(r'\s+'), ' ') ?? '';
                    if (normalized.length < 2) return 'Họ tên cần có ít nhất 2 ký tự';
                    if (normalized.length > 150) return 'Họ tên không được quá 150 ký tự';
                    return null;
                  },
                ),
                const SizedBox(height: 16),
                TextFormField(
                  key: const ValueKey('profile-email'),
                  controller: _emailController,
                  keyboardType: TextInputType.emailAddress,
                  decoration: const InputDecoration(
                    labelText: 'Email mới',
                    prefixIcon: Icon(Icons.email_outlined),
                  ),
                ),
                const SizedBox(height: 10),
                OutlinedButton.icon(
                  onPressed: _sendingEmailCode ? null : _requestEmailCode,
                  icon: _sendingEmailCode
                      ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                      : const Icon(Icons.mark_email_read_outlined),
                  label: const Text('Gửi mã xác minh email'),
                ),
                if (_emailChallengeId != null) ...[
                  const SizedBox(height: 12),
                  TextFormField(
                    controller: _otpController,
                    keyboardType: TextInputType.number,
                    maxLength: 6,
                    decoration: const InputDecoration(
                      labelText: 'Mã OTP gửi đến email mới',
                      prefixIcon: Icon(Icons.lock_clock_outlined),
                    ),
                  ),
                  OutlinedButton(
                    onPressed: _confirmingEmail ? null : _confirmEmailChange,
                    child: _confirmingEmail
                        ? const CircularProgressIndicator()
                        : const Text('Xác minh và cập nhật email'),
                  ),
                ],
                const SizedBox(height: 16),
                TextFormField(
                  key: const ValueKey('profile-phone'),
                  initialValue: user?.phone ?? 'Chưa cập nhật',
                  readOnly: true,
                  decoration: const InputDecoration(
                    labelText: 'Số điện thoại',
                    prefixIcon: Icon(Icons.phone_outlined),
                  ),
                ),
                const SizedBox(height: 28),
                CustomButton(
                  text: 'Lưu thay đổi',
                  isLoading: _isLoading,
                  onPressed: _save,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
