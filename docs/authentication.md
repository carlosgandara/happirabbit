# Shared authentication

All modules use auth.py and the same account. Check registration, verification, sign-in and password recovery with a disposable inbox. Test Google from registration and sign-in separately, including callback, setup and returning sign-in. Confirm saved data after switching modules and signing back in. Confirm logout protects private routes.

Only the designated verified account with a database grant can select Administrator. Verify an ordinary user cannot access either admin endpoint. Never grant access based on an email match alone.

## Google setup and local profile checks

The registration callback checks the verified Google identity through the existing sign-in route before showing password setup. Check that a linked identity reaches its existing profile, only google_signup_available reveals the setup form, and an unlinked matching email stays protected. Check consent and opt-out links beside the required confirmations.

For this Windows development installation, run the standard launcher from the repository root. It loads the Windows user's encrypted local credentials, verifies the restored database and starts the normal app with its restricted account.

```powershell
powershell -NoProfile -ExecutionPolicy RemoteSigned -File .\start-local.ps1
```

### Direct Google login and password fallback

The Google buttons on sign-in and registration start the provider handoff directly. Both callbacks require the saved per-tab nonce and verify the issuer and subject before opening an existing session. After required policy checks, Google opens /timer in User mode. A verified administrator can select Switch mode to enter administration. Email login keeps the original mode choice.

A Google startup failure leaves the form available. A failed sign-in callback returns to /login. The password created at Google registration works independently of the provider. Use Forgot password to reset it via a verified inbox. Both methods require the application database. Never create a replacement profile or link an identity solely by matching email.

Run the isolated test_google_timer_and_password case, then verify both entry buttons and callback redirects in a browser using an authorized disposable account before release.

### Returning sessions

The root and /timer show the timer. The Home control opens /home. A valid login skips the login form. Admin permissions still require explicit selection. Access cookies last five minutes and the database session expires after 30 days without sliding renewal. Parallel refreshes can recover the same replacement for less than ten seconds. An interrupted renewal beyond that window may require signing in again. Run test_session_return and test_session_expiry for sleep, browser restart, stale replay, logout and session expiration.
