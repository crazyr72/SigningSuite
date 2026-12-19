Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "`n      <div className=""mt-3"">" -Encoding utf8
Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "        <div className=""mb-3"">" -Encoding utf8
Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "          <Button onClick={() => setActiveTab(""create"")} className={`btn ${activeTab === ""create"" ? ""btn-primary"" : ""btn-outline-primary""} me-2`}>" -Encoding utf8
Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "            Create Self-Signed Certificate" -Encoding utf8
Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "          </Button>" -Encoding utf8
Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "          <Button onClick={() => setActiveTab(""import"")} className={`btn ${activeTab === ""import"" ? ""btn-primary"" : ""btn-outline-primary""} me-2`}>" -Encoding utf8
Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "            Import Existing .pfx" -Encoding utf8
Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "          </Button>" -Encoding utf8
Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "          <Button onClick={() => setActiveTab(""manage"")} className={`btn ${activeTab === ""manage"" ? ""btn-primary"" : ""btn-outline-primary""}`}>" -Encoding utf8
Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "            Manage Certificates" -Encoding utf8
Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "          </Button>" -Encoding utf8
Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "        </div>" -Encoding utf8
Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "" -Encoding utf8
Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "        {activeTab === ""create"" && (" -Encoding utf8
Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "          <Card className=""mt-3"">" -Encoding utf8
Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "            <Card.Body>" -Encoding utf8
Add-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value "              <Form onSubmit={handleCreate}>" -Encoding utf8
Write-Host "PART1_DONE"