import 'dart:async';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/constants/app_colors.dart';
import '../../providers/auth_provider.dart';
import '../../services/auth_service.dart';
import '../../widgets/custom_button.dart';
import '../../widgets/otp_input_field.dart';
import '../../widgets/auth_brand_header.dart';
import 'login_screen.dart';

class VerifyOtpScreen extends StatefulWidget {
  final String challengeId;
  final String email;

  const VerifyOtpScreen({
    super.key,
    required this.challengeId,
    required this.email,
  });

  @override
  State<VerifyOtpScreen> createState() => _VerifyOtpScreenState();
}

class _VerifyOtpScreenState extends State<VerifyOtpScreen> {
  late String _currentChallengeId;
  String _otpCode = '';
  int _otpFieldVersion = 0;
  int _countdown = 30;
  Timer? _timer;
  bool _canResend = false;
  bool _otpLocked = false;
  bool _isResending = false;

  @override
  void initState() {
    super.initState();
    _currentChallengeId = widget.challengeId;
    _startTimer();
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  void _startTimer() {
    setState(() {
      _countdown = 30;
      _canResend = false;
    });
    _timer?.cancel();
    _timer = Timer.periodic(const Duration(seconds: 1), (timer) {
      if (_countdown > 0) {
        setState(() {
          _countdown--;
        });
      } else {
        setState(() {
          _canResend = true;
        });
        timer.cancel();
      }
    });
  }

  void _handleResend() async {
    if (!_canResend || _isResending) return;
    setState(() => _isResending = true);

    try {
      final res = await AuthService.resendOtp(_currentChallengeId);
      setState(() {
        _currentChallengeId = res['challenge_id'] as String;
        _otpFieldVersion++;
        _otpCode = '';
        _otpLocked = false;
      });
      _startTimer();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Mã OTP mới đã được gửi đến email của bạn!'),
          backgroundColor: AppColors.success,
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(e.toString()),
          backgroundColor: AppColors.error,
        ),
      );
    } finally {
      if (mounted) setState(() => _isResending = false);
    }
  }

  void _handleVerify() async {
    if (_otpLocked) return;
    if (_otpCode.length < 6) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Vui lòng nhập đầy đủ 6 chữ số OTP'),
          backgroundColor: AppColors.warning,
        ),
      );
      return;
    }

    final authProvider = context.read<AuthProvider>();
    try {
      await authProvider.verifyRegistration(_currentChallengeId, _otpCode);

      if (!mounted) return;
      showDialog(
        context: context,
        barrierDismissible: false,
        builder: (ctx) => AlertDialog(
          shape:
              RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
          title: Row(
            children: const [
              Icon(Icons.check_circle, color: AppColors.success, size: 28),
              SizedBox(width: 10),
              Text('Kích hoạt thành công',
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
            ],
          ),
          content: const Text(
            'Tài khoản ngân hàng của bạn đã được kích hoạt thành công. Vui lòng đăng nhập để bắt đầu giao dịch.',
          ),
          actions: [
            ElevatedButton(
              onPressed: () {
                Navigator.of(ctx).pop();
                Navigator.of(context).pushAndRemoveUntil(
                  MaterialPageRoute(builder: (_) => const LoginScreen()),
                  (route) => false,
                );
              },
              child: const Text('Đăng nhập ngay'),
            ),
          ],
        ),
      );
    } catch (e) {
      if (!mounted) return;
      final reachedAttemptLimit = e.toString().contains('OTP attempt limit reached');
      if (reachedAttemptLimit) {
        setState(() {
          _otpLocked = true;
          _otpCode = '';
        });
      }
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(reachedAttemptLimit
              ? 'Bạn đã nhập sai OTP 5 lần. Mã này đã bị hủy; hãy gửi lại mã mới để tiếp tục.'
              : e.toString()),
          backgroundColor: AppColors.error,
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final authProvider = context.watch<AuthProvider>();

    return Scaffold(
      appBar: AppBar(
        title: const Text('Xác thực OTP'),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const AuthBrandHeader(
                title: 'Xác nhận địa chỉ email',
                subtitle: 'Nhập mã bảo mật để kích hoạt tài khoản.',
                icon: Icons.mark_email_read_outlined,
              ),
              const SizedBox(height: 18),
              Center(
                child: Text(
                  'Hệ thống đã gửi mã OTP 6 chữ số đến địa chỉ:\n${widget.email}',
                  textAlign: TextAlign.center,
                  style: const TextStyle(
                    fontSize: 14,
                    color: AppColors.textSecondary,
                    height: 1.4,
                  ),
                ),
              ),
              const SizedBox(height: 8),

              // Local development hint
              Container(
                margin: const EdgeInsets.symmetric(vertical: 12),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: const Color(0xFFEAF0F8),
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: const Color(0xFFD8E3F0)),
                ),
                child: Row(
                  children: const [
                    Icon(Icons.info_outline,
                        color: AppColors.primary, size: 20),
                    SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Kiểm tra hòm thư Mailpit tại http://localhost:8025 để lấy mã OTP.',
                        style: TextStyle(
                            fontSize: 12, color: AppColors.primaryDark),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 20),

              if (_otpLocked) ...[
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: AppColors.error.withValues(alpha: 0.08),
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: AppColors.error.withValues(alpha: 0.25)),
                  ),
                  child: const Text(
                    'Bạn đã nhập sai mã OTP 5 lần. Mã hiện tại đã bị hủy. '
                    'Gửi lại mã mới để tiếp tục xác minh.',
                    style: TextStyle(color: AppColors.error, fontSize: 13),
                    textAlign: TextAlign.center,
                  ),
                ),
                const SizedBox(height: 16),
              ],

              // 6 OTP Digit Inputs
              OtpInputField(
                key: ValueKey(_otpFieldVersion),
                length: 6,
                onChanged: (code) {
                  _otpCode = code;
                },
                onCompleted: (code) {
                  _otpCode = code;
                  _handleVerify();
                },
              ),
              const SizedBox(height: 32),

              CustomButton(
                text: 'Xác nhận kích hoạt',
                isLoading: authProvider.isLoading,
                onPressed: _otpLocked ? null : _handleVerify,
              ),
              const SizedBox(height: 24),

              // Resend countdown
              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    _canResend
                        ? 'Chưa nhận được mã? '
                        : 'Gửi lại mã sau ${_countdown}s',
                    style: const TextStyle(color: AppColors.textSecondary),
                  ),
                  if (_canResend)
                    TextButton(
                      onPressed: _isResending ? null : _handleResend,
                      child: Text(
                        _isResending ? 'Đang gửi...' : 'Gửi lại ngay',
                        style: TextStyle(
                          color: AppColors.primary,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
