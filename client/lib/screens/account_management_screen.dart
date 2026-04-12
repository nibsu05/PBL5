import 'package:flutter/material.dart';
import '../services/api_client.dart';

class AccountManagementScreen extends StatefulWidget {
  final ApiClient apiClient;

  const AccountManagementScreen({super.key, required this.apiClient});

  @override
  State<AccountManagementScreen> createState() => _AccountManagementScreenState();
}

class _AccountManagementScreenState extends State<AccountManagementScreen> {
  List<Map<String, dynamic>> _users = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadUsers();
  }

  Future<void> _loadUsers() async {
    setState(() => _isLoading = true);
    final users = await widget.apiClient.getUsers();
    if (mounted) {
      setState(() {
        _users = users;
        _isLoading = false;
      });
    }
  }

  void _showUserDialog({Map<String, dynamic>? user}) {
    final usernameCtrl = TextEditingController(text: user?['username']);
    final passwordCtrl = TextEditingController();
    String role = user?['role'] ?? 'teacher';
    bool obscure = true;

    showDialog(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setStateDialog) => AlertDialog(
          backgroundColor: const Color(0xFF1E1E2E),
          title: Text(user == null ? 'Tạo tài khoản mới' : 'Sửa tài khoản', style: const TextStyle(color: Colors.white)),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: usernameCtrl,
                enabled: user == null,
                style: const TextStyle(color: Colors.white),
                decoration: const InputDecoration(labelText: 'Tên đăng nhập', labelStyle: TextStyle(color: Colors.white70)),
              ),
              const SizedBox(height: 16),
              TextField(
                controller: passwordCtrl,
                obscureText: obscure,
                style: const TextStyle(color: Colors.white),
                decoration: InputDecoration(
                  labelText: user == null ? 'Mật khẩu' : 'Mật khẩu mới (Bỏ trống để giữ nguyên)',
                  labelStyle: const TextStyle(color: Colors.white70),
                  suffixIcon: IconButton(
                    icon: Icon(obscure ? Icons.visibility : Icons.visibility_off, color: Colors.white54),
                    onPressed: () => setStateDialog(() => obscure = !obscure),
                  ),
                ),
              ),
              const SizedBox(height: 16),
              DropdownButtonFormField<String>(
                value: role,
                dropdownColor: const Color(0xFF2E2E3E),
                style: const TextStyle(color: Colors.white),
                decoration: const InputDecoration(labelText: 'Phân quyền', labelStyle: TextStyle(color: Colors.white70)),
                items: const [
                  DropdownMenuItem(value: 'teacher', child: Text('Giáo viên')),
                  DropdownMenuItem(value: 'admin', child: Text('Quản trị viên')),
                ],
                onChanged: (val) => setStateDialog(() => role = val!),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx),
              child: const Text('Hủy', style: TextStyle(color: Colors.white54)),
            ),
            ElevatedButton(
              style: ElevatedButton.styleFrom(backgroundColor: const Color(0xFF00C896), foregroundColor: Colors.white),
              onPressed: () async {
                final uname = usernameCtrl.text.trim();
                final pass = passwordCtrl.text;
                
                if (user == null) {
                  if (uname.isEmpty || pass.isEmpty) return;
                  await widget.apiClient.createUser(uname, pass, role);
                } else {
                  await widget.apiClient.updateUser(user['id'], password: pass.isEmpty ? null : pass, role: role);
                }
                if (mounted) Navigator.pop(ctx);
                _loadUsers();
              },
              child: const Text('Lưu'),
            ),
          ],
        ),
      ),
    );
  }

  void _deleteUser(int id) async {
    final success = await widget.apiClient.deleteUser(id);
    if (success) {
      _loadUsers();
    } else {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Không thể xóa tài khoản. (Cần ít nhất 1 tài khoản)')));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0D0D1A),
      appBar: AppBar(
        title: const Text('Quản trị Tài khoản'),
        backgroundColor: Colors.transparent,
        elevation: 0,
        actions: [
          IconButton(icon: const Icon(Icons.add), onPressed: () => _showUserDialog())
        ],
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator(color: Color(0xFF00C896)))
          : ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: _users.length,
              itemBuilder: (ctx, i) {
                final u = _users[i];
                return Card(
                  color: const Color(0xFF1E1E2E),
                  margin: const EdgeInsets.only(bottom: 12),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
                  child: ListTile(
                    leading: CircleAvatar(
                      backgroundColor: u['role'] == 'admin' ? const Color(0xFFB48EFF) : const Color(0xFF00C896),
                      child: Icon(u['role'] == 'admin' ? Icons.admin_panel_settings : Icons.person, color: Colors.white),
                    ),
                    title: Text(u['username'], style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
                    subtitle: Text('Vai trò: ${u['role']}', style: const TextStyle(color: Colors.white70)),
                    trailing: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        IconButton(
                          icon: const Icon(Icons.edit, color: Colors.white54),
                          onPressed: () => _showUserDialog(user: u),
                        ),
                        IconButton(
                          icon: const Icon(Icons.delete, color: Colors.redAccent),
                          onPressed: () => _deleteUser(u['id']),
                        ),
                      ],
                    ),
                  ),
                );
              },
            ),
    );
  }
}
