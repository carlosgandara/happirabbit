# Shared authentication

All modules use auth.py and the same account. Check registration, verification, sign-in and password recovery with a disposable inbox. Test Google from registration and sign-in separately, including callback, setup and returning sign-in. Confirm saved data after switching modules and signing back in. Confirm logout protects private routes.

Only the designated verified account with a database grant can select Administrator. Verify an ordinary user cannot access either admin endpoint. Never grant access based on an email match alone.

## Google setup and local profile checks

The registration callback checks the verified Google identity through the existing sign-in route before showing password setup. Check that a linked identity reaches its existing profile, only google_signup_available reveals the setup form, and an unlinked matching email stays protected. Check consent and opt-out links beside the required confirmations.

For this Windows development installation, run the standard launcher from the repository root. It loads the Windows user's encrypted local credentials, verifies the restored database and starts the normal app with its restricted account.

```powershell
powershell -NoProfile -ExecutionPolicy RemoteSigned -File .\start-local.ps1
```
