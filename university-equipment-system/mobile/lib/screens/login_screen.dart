import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../config/api_config.dart';
import '../config/theme.dart';
import '../providers/auth_provider.dart';
import '../widgets/common.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _username = TextEditingController();
  final _password = TextEditingController();
  bool _obscure = true;

  @override
  void dispose() {
    _username.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    FocusScope.of(context).unfocus();
    final auth = context.read<AuthProvider>();
    await auth.login(_username.text, _password.text);
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    return Scaffold(
      body: SafeArea(
        child: Center(          child: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 32),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 420),
              child: AutofillGroup(
                child: Form(
                  key: _formKey,
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Center(child: BrandMark(size: 64)),
                      const SizedBox(height: 20),
                      Text('UniEquip', textAlign: TextAlign.center, style: theme.textTheme.headlineSmall),
                      const SizedBox(height: 6),
                      Text(
                        'Reserve, borrow and return university equipment',
                        textAlign: TextAlign.center,
                        style: theme.textTheme.bodyMedium?.copyWith(color: AppTheme.mutedOf(context)),
                      ),
                      const SizedBox(height: 28),
                      Card(
                        margin: EdgeInsets.zero,
                        child: Padding(
                          padding: const EdgeInsets.fromLTRB(20, 22, 20, 20),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.stretch,
                            children: [
                              Text('Sign in', style: theme.textTheme.titleLarge),
                              const SizedBox(height: 4),
                              Text('Use your university account.',
                                  style: theme.textTheme.bodyMedium?.copyWith(color: AppTheme.mutedOf(context))),
                              const SizedBox(height: 20),
                              if (auth.sessionNotice != null) ...[
                                InlineBanner(
                                  icon: Icons.info_outline,
                                  color: AppTheme.tone(context, AppTheme.warning),
                                  text: auth.sessionNotice!,
                                ),
                                const SizedBox(height: 14),
                              ],
                              TextFormField(
                                key: const Key('login_username'),
                                controller: _username,
                                textInputAction: TextInputAction.next,
                                autocorrect: false,
                                enableSuggestions: false,
                                keyboardType: TextInputType.text,
                                autofillHints: const [AutofillHints.username],
                                decoration: const InputDecoration(
                                  labelText: 'Username',
                                  prefixIcon: Icon(Icons.person_outline),
                                ),
                                validator: (v) => Validators.required(v, 'Username'),
                              ),
                              const SizedBox(height: 14),
                              TextFormField(
                                key: const Key('login_password'),
                                controller: _password,
                                obscureText: _obscure,
                                textInputAction: TextInputAction.done,
                                onFieldSubmitted: (_) => _submit(),
                                autofillHints: const [AutofillHints.password],
                                decoration: InputDecoration(
                                  labelText: 'Password',
                                  prefixIcon: const Icon(Icons.lock_outline),
                                  suffixIcon: IconButton(
                                    tooltip: _obscure ? 'Show password' : 'Hide password',
                                    icon: Icon(_obscure ? Icons.visibility_outlined : Icons.visibility_off_outlined),
                                    onPressed: () => setState(() => _obscure = !_obscure),
                                  ),
                                ),
                                validator: (v) => Validators.required(v, 'Password'),
                              ),
                              if (auth.error != null) ...[
                                const SizedBox(height: 14),
                                InlineBanner(
                                  icon: Icons.error_outline,
                                  color: scheme.error,
                                  text: auth.error!,
                                  textKey: const Key('login_error'),
                                ),
                              ],
                              const SizedBox(height: 20),
                              FilledButton(
                                key: const Key('login_submit'),
                                onPressed: auth.busy ? null : _submit,
                                child: auth.busy
                                    ? SizedBox(
                                        height: 22,
                                        width: 22,
                                        child: CircularProgressIndicator(strokeWidth: 2.5, color: scheme.onPrimary),
                                      )
                                    : const Text('Sign In'),
                              ),
                            ],
                          ),
                        ),
                      ),
                      const SizedBox(height: 20),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Icon(Icons.dns_outlined, size: 14, color: AppTheme.mutedOf(context)),
                          const SizedBox(width: 6),
                          Flexible(
                            child: Text(
                              'Server: ${ApiConfig.baseUrl}',
                              textAlign: TextAlign.center,
                              overflow: TextOverflow.ellipsis,
                              style: theme.textTheme.bodySmall?.copyWith(color: AppTheme.mutedOf(context)),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}