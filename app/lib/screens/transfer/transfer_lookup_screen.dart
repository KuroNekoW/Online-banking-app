import 'package:flutter/material.dart';
import '../../core/constants/app_colors.dart';
import '../../models/transfer_model.dart';
import '../../services/transfer_service.dart';
import 'transfer_success_screen.dart';

class TransferLookupScreen extends StatefulWidget {
  const TransferLookupScreen({super.key});

  @override
  State<TransferLookupScreen> createState() => _TransferLookupScreenState();
}

class _TransferLookupScreenState extends State<TransferLookupScreen> {
  final _referenceController = TextEditingController();
  bool _isLoading = false;
  String? _error;

  @override
  void dispose() {
    _referenceController.dispose();
    super.dispose();
  }

  Future<void> _lookup() async {
    final reference = _referenceController.text.trim();
    if (reference.isEmpty) {
      setState(() => _error = 'Nhập mã tham chiếu giao dịch để tra cứu.');
      return;
    }
    setState(() {
      _isLoading = true;
      _error = null;
    });
    try {
      final transfer = await TransferService.getTransferByReference(reference);
      if (!mounted) return;
      await Navigator.push<void>(
        context,
        MaterialPageRoute(
          builder: (_) => TransferSuccessScreen(
            transfer: transfer,
            destinationAccountNumber:
                transfer.destinationAccountNumber ?? 'Không có thông tin',
            destinationBankName: transfer.destinationBankCode ?? 'SE113 Bank',
          ),
        ),
      );
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Tra cứu giao dịch')),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(
                'Nhập mã tham chiếu trên biên nhận để xem lại trạng thái giao dịch.',
                style: TextStyle(color: AppColors.textSecondary),
              ),
              const SizedBox(height: 16),
              TextField(
                controller: _referenceController,
                textCapitalization: TextCapitalization.characters,
                textInputAction: TextInputAction.search,
                onSubmitted: (_) => _lookup(),
                decoration: const InputDecoration(
                  labelText: 'Mã tham chiếu',
                  hintText: 'Ví dụ: TRF-…',
                  prefixIcon: Icon(Icons.tag),
                  border: OutlineInputBorder(),
                ),
              ),
              if (_error != null) ...[
                const SizedBox(height: 12),
                Text(_error!, style: const TextStyle(color: AppColors.error)),
              ],
              const SizedBox(height: 16),
              FilledButton.icon(
                onPressed: _isLoading ? null : _lookup,
                icon: _isLoading
                    ? const SizedBox(
                        width: 18,
                        height: 18,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.search),
                label: const Text('Tra cứu'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
