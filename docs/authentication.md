# Shared authentication

All modules use auth.py and the same account. Check registration, verification, sign-in and password recovery with a disposable inbox. Test Google from registration and sign-in separately, including callback, setup and returning sign-in. Confirm saved data after switching modules and signing back in. Confirm logout protects private routes.

Only the designated verified account with a database grant can select Administrator. Verify an ordinary user cannot access either admin endpoint. Never grant access based on an email match alone.
