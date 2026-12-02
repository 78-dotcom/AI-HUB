# MFQ Quantum Simulator CI

The `MFQ quantum simulator tests` GitHub Actions workflow runs on every push and pull request targeting `mfq-quantum-lab-service`.

It executes the repository unit tests, the quantum simulator and dual-backend API tests, and Python compile checks. A successful Render deployment only confirms that the service builds and starts; it does not replace these CI test results.
