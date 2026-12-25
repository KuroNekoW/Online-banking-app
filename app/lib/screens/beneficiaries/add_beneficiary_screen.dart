import 'package:flutter/material.dart';
import '../../core/constants/app_colors.dart';
import '../../models/beneficiary_model.dart';
import '../../core/network/api_client.dart';
import '../../services/banking_service.dart';
import '../../widgets/custom_button.dart';
import '../../widgets/custom_text_field.dart';

class AddBeneficiaryScreen extends StatefulWidget {
  const AddBeneficiaryScreen({super.key, this.beneficiary});
  final BeneficiaryModel? beneficiary;

  @override
  State<AddBeneficiaryScreen> createState() => _AddBeneficiaryScreenState();
}

class _AddBeneficiaryScreenState extends State<AddBeneficiaryScreen> {
  final _formKey = GlobalKey<FormState>();
  final _nicknameController = TextEditingController();
  final _accountNumberController = TextEditingController();
  final _accountNameController = TextEditingController();

  String? _selectedBank = 'INTERNAL';
  bool _isLoading = false;

  @override
  void initState() {
    super.initState();
    final item = widget.beneficiary;
    if (item != null) {
      _nicknameController.text = item.nickname;
      _accountNumberController.text = item.accountNumber;
      _accountNameController.text = item.accountName;
      _selectedBank = item.bankCode ?? 'INTERNAL';
    }
  }

  final List<Map<String, String>> _banks = const [
    {'code': 'INTERNAL', 'name': 'Nội bộ ngân hàng SE113'},
    {'code': 'VCB', 'name': 'Vietcombank'},
    {'code': 'TCB', 'name': 'Techcombank'},
    {'code': 'MB', 'name': 'MBBank'},
    {'code': 'ACB', 'name': 'ACB'},
    {'code': 'VPB', 'name': 'VPBank'},
    {'code': 'BIDV', 'name': 'BIDV'},
  ];

  @override
  void dispose() {
    _nicknameController.dispose();
    _accountNumberController.dispose();
    _accountNameController.dispose();
    super.dispose();
  }

  void _handleSave() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() => _isLoading = true);
    try {
      final isInternal = _selectedBank == 'INTERNAL';
      final nickname = _nicknameController.text.trim();
      final accountNumber = _accountNumberController.text.trim();
      final accountName = _accountNameController.text.trim();
      final bankCode = isInternal ? null : _selectedBank;
      if (widget.beneficiary == null) {
        await BankingService.createBeneficiary(
          nickname: nickname,
          accountNumber: accountNumber,
          accountName: accountName,
          bankCode: bankCode,
        );
      } else {
        await BankingService.updateBeneficiary(
          beneficiaryId: widget.beneficiary!.id,
          nickname: nickname,
          accountNumber: accountNumber,
          accountName: accountName,
          bankCode: bankCode,
        );
      }

      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(widget.beneficiary == null
              ? 'Đã thêm người thụ hưởng thành công.'
              : 'Đã cập nhật người thụ hưởng.'),
          backgroundColor: AppColors.success,
        ),
      );
      Navigator.pop(context, true);
    } catch (e) {
      if (!mounted) return;
      final message = e is ApiException && e.statusCode == 409
          ? 'Người thụ hưởng với số tài khoản và ngân hàng này đã được lưu.'
          : e.toString();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(message), backgroundColor: AppColors.error),
      );
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(widget.beneficiary == null
            ? 'Thêm người thụ hưởng'
            : 'Chỉnh sửa người thụ hưởng'),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
          child: Form(
            key: _formKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                CustomTextField(
                  controller: _nicknameController,
                  label: 'Tên gợi nhớ',
                  hint: 'Ví dụ: Mẹ, Bạn Hào, Anh Minh',
                  prefixIcon: Icons.badge_outlined,
                  validator: (val) {
                    if (val == null || val.trim().isEmpty) return 'Vui lòng nhập tên gợi nhớ';
                    if (val.trim().length > 100) return 'Tên gợi nhớ tối đa 100 ký tự';
                    return null;
                  },
                ),
                const SizedBox(height: 16),

                const Text(
                  'Ngân hàng thụ hưởng',
                  style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: AppColors.textPrimary),
                ),
                const SizedBox(height: 6),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 14),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: AppColors.divider),
                  ),
                  child: DropdownButtonHideUnderline(
                    child: DropdownButton<String>(
                      value: _selectedBank,
                      isExpanded: true,
                      items: _banks.map((bank) {
                        return DropdownMenuItem<String>(
                          value: bank['code'],
                          child: Text(bank['name']!),
                        );
                      }).toList()
                        ..addAll(
                          _selectedBank != null &&
                                  !_banks.any((bank) => bank['code'] == _selectedBank)
                              ? [
                                  DropdownMenuItem<String>(
                                    value: _selectedBank,
                                    child: Text(_selectedBank!),
                                  ),
                                ]
                              : [],
                        ),
                      onChanged: (val) {
                        setState(() {
                          _selectedBank = val;
                        });
                      },
                    ),
                  ),
                ),
                const SizedBox(height: 16),

                CustomTextField(
                  controller: _accountNumberController,
                  label: 'Số tài khoản',
                  hint: 'Nhập số tài khoản ngân hàng',
                  prefixIcon: Icons.account_box_outlined,
                  keyboardType: TextInputType.number,
                  validator: (val) {
                    if (val == null || val.trim().isEmpty) return 'Vui lòng nhập số tài khoản';
                    if (val.trim().length < 4 || val.trim().length > 34) {
                      return 'Số tài khoản phải từ 4 đến 34 ký tự';
                    }
                    return null;
                  },
                ),
                const SizedBox(height: 16),

                CustomTextField(
                  controller: _accountNameController,
                  label: 'Tên chủ tài khoản',
                  hint: 'NGUYEN VAN B',
                  prefixIcon: Icons.person_outline,
                  validator: (val) {
                    if (val == null || val.trim().isEmpty) return 'Vui lòng nhập tên chủ tài khoản';
                    if (val.trim().length < 2 || val.trim().length > 150) {
                      return 'Tên chủ tài khoản phải từ 2 đến 150 ký tự';
                    }
                    return null;
                  },
                ),
                const SizedBox(height: 32),

                CustomButton(
                  text: widget.beneficiary == null ? 'Lưu thông tin' : 'Lưu thay đổi',
                  isLoading: _isLoading,
                  onPressed: _handleSave,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
