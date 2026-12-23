# Existing-host deployment (no new services)

Apply this patch to the source before the optional cloud-production patch. Do not install a VM, Redis, PostgreSQL, Judge0, NGINX or Kubernetes for this profile. Keep existing Vercel and Render services and Appwrite credentials. No additional hosting is provisioned by this patch.

In the existing Render service set HIGHHX_FREE_MODE=1, HIGHHX_WASM_ENABLED=1, HIGHHX_WORKERS=1, HIGHHX_WASM_WORKERS=1, HIGHHX_QUEUE_SLOTS=4. Leave HIGHHX_DATABASE_URL unset if using the existing SQLite/Appwrite snapshot setup. Free mode ignores Redis and native Judge0 endpoints. Do not enable trusted local execution. Existing Render blueprint values may require manual updates. Do not delete existing data or credentials.

Only installed Python/QuickJS WASI runtimes and SQL are advertised. Build-time precompiled WASM runtime modules and Python standard-library bytecode are reused by the existing worker; this is not a user C/C++ compilation cache. Each test still executes in a fresh store. Other languages are unavailable rather than faked. Queue slots include running jobs; overload returns HTTP 429. Inputs are bounded to 1000 cases, 64 KiB each, 2 MiB combined. The defaults prioritize memory over throughput; measure before increasing them.

Existing Appwrite snapshots are periodic and quota-limited; Render ephemeral storage can lose work between snapshots. This profile is single-instance and cannot promise uninterrupted availability or 4000 concurrent submissions. No Firecracker/Isolate or additional monitoring service is deployed. Existing authenticated /metrics endpoint remains available. Do not run a 4000-user load test against a shared free host without permission and a staged capacity plan.

Verify /health and /api/languages after deployment, then submit actual Python, JavaScript and SQL problems. Verify an unsupported language returns unavailable and that overload is rejected. Check Render logs and Appwrite snapshot health. The build still downloads the existing pinned WASI runtime assets; this patch does not verify their availability or checksums against the network.
