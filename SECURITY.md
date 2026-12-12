# Security Policy — NAR OVERPOWERED V2.0

## Security Design Principles
1. **Least Privilege**: The main application runs with standard-user privileges. Administrator elevation is requested only on demand for approved operations requiring `HKLM` or service access.
2. **Allowlisted Operations**: Neither the UI, imported JSON profiles, nor the elevated helper accepts arbitrary PowerShell or CMD strings.
3. **Security Defaults Intact**: NAR OVERPOWERED V2.0 never disables Windows Defender, Windows Firewall, UAC, Secure Boot, TPM, or Windows Update.
4. **No Obfuscation or Evasion**: Binaries are built cleanly from open source with standard PE metadata and SHA-256 checksums.
5. **Update Verification**: Update checks use HTTPS exclusively against `api.github.com/repos/8pog/Nar-Overpowered/releases/latest` and never auto-execute downloaded files.

## Reporting a Vulnerability
Please report security issues privately via [GitHub Security Advisories](https://github.com/8pog/Nar-Overpowered/security/advisories) or through [nar.best](https://nar.best/contact.html).
