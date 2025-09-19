# PowerShell script to create a Certificate Signing Request (CSR)
# This CSR can be submitted to your organization's Certificate Authority

# Certificate subject information - UPDATE THESE VALUES
$Subject = "CN=PowerBI-MCP-Service,O=YourOrganization,C=US"
$KeyLength = 2048
$HashAlgorithm = "SHA256"
$KeySpec = "KeyExchange"
$KeyUsage = "DigitalSignature,KeyEncipherment"

# Create the certificate request configuration
$CertReq = @"
[NewRequest]
Subject = "$Subject"
KeyLength = $KeyLength
KeyAlgorithm = RSA
HashAlgorithm = $HashAlgorithm
KeySpec = $KeySpec
KeyUsage = $KeyUsage
MachineKeySet = false
Silent = true
SMIME = false
PrivateKeyArchive = false
UserProtected = false
UseExistingKeySet = false
ProviderName = "Microsoft RSA SChannel Cryptographic Provider"
ProviderType = 12
RequestType = PKCS10

[EnhancedKeyUsageExtension]
OID=1.3.6.1.5.5.7.3.2 ; Client Authentication
"@

# Save the INF file
$InfFile = "C:\temp\PowerBI-MCP.inf"
$CertReq | Out-File -FilePath $InfFile -Encoding ASCII

# Generate the CSR
$CsrFile = "C:\temp\PowerBI-MCP.csr"
Write-Host "Creating Certificate Signing Request..." -ForegroundColor Yellow
certreq -new $InfFile $CsrFile

if (Test-Path $CsrFile) {
    Write-Host "Certificate Signing Request created successfully!" -ForegroundColor Green
    Write-Host "CSR file location: $CsrFile" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Contents of CSR file:" -ForegroundColor Cyan
    Get-Content $CsrFile
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "1. Submit the CSR file ($CsrFile) to your organization's Certificate Authority"
    Write-Host "2. Once you receive the signed certificate, install it using:"
    Write-Host "   certreq -accept <path-to-signed-certificate>.cer"
    Write-Host "3. Export the installed certificate with private key as .pfx for use with PowerBI MCP"
} else {
    Write-Host "Failed to create CSR. Please check the error messages above." -ForegroundColor Red
}
