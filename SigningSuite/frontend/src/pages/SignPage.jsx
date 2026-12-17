import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import {
  Container, Row, Col, Card, Form, Button, Table, Alert,
  ListGroup, ListGroupItem, Spinner, Badge,
} from "react-bootstrap";
import { signFiles, downloadSignedFile, listCertificates } from "../api";

const UPLOAD_OPTION = "__upload__";

export default function SignPage() {
  const [files, setFiles] = useState([]);
  const [storedCerts, setStoredCerts] = useState([]);
  const [loadingCerts, setLoadingCerts] = useState(true);
  const [selectedCert, setSelectedCert] = useState(UPLOAD_OPTION);
  const [pfxFile, setPfxFile] = useState(null);
  const [password, setPassword] = useState("");
  const [timestampUrl, setTimestampUrl] = useState("");
  const [outputMode, setOutputMode] = useState("in_place");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [results, setResults] = useState([]);

  useEffect(() => {
    let cancelled = false;

    const loadCertificates = async () => {
      try {
        const response = await listCertificates();
        if (cancelled) return;
        const certs = response.data?.certificates || [];
        setStoredCerts(certs);
        if (certs.length > 0) {
          setSelectedCert(certs[0].name);
        }
      } catch {
        // Keep upload mode available if stored certificates cannot be loaded.
      } finally {
        if (!cancelled) {
          setLoadingCerts(false);
        }
      }
    };

    loadCertificates();
    return () => {
      cancelled = true;
    };
  }, []);

  const selectedCertDetails = storedCerts.find((cert) => cert.name === selectedCert) || null;

  const handleFileChange = (e) => {
    const newFiles = Array.from(e.target.files || []);
    setFiles([...files, ...newFiles]);
    e.target.value = "";
  };

  const removeFile = (index) => {
    setFiles(files.filter((_, i) => i !== index));
  };

  const handlePfxChange = (e) => {
    setPfxFile(e.target.files?.[0] || null);
  };

  const handleSign = async (e) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setResults([]);
    setLoading(true);

    if (!files.length) {
      setError("Add at least one file to sign.");
      setLoading(false);
      return;
    }

    const usingUpload = selectedCert === UPLOAD_OPTION;
    if (usingUpload && !pfxFile) {
      setError("Choose a .pfx certificate file.");
      setLoading(false);
      return;
    }

    if (!usingUpload && !selectedCert) {
      setError("Select a signing certificate.");
      setLoading(false);
      return;
    }

    if (!password) {
      setError("Enter the password for the .pfx certificate.");
      setLoading(false);
      return;
    }

    const formData = new FormData();
    files.forEach((file) => formData.append("files", file));
    if (usingUpload) {
      formData.append("pfx_file", pfxFile);
    } else {
      formData.append("certificate_name", selectedCert);
    }
    formData.append("password", password);
    if (timestampUrl) formData.append("timestamp_url", timestampUrl);
    formData.append("output_folder", outputMode);

    try {
      const response = await signFiles(formData);
      setSuccess(response.data.summary || "Signing complete.");
      setResults(response.data.files || []);
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Signing failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = (name) => {
    window.location.href = downloadSignedFile(name);
  };

  return (
    <Container>
      <Row className="mb-4">
        <Col>
          <h2>Sign Files</h2>
          <p className="text-muted">
            Upload executable files (.exe, .dll, .msi, .ps1, etc.) and sign them with a code-signing certificate.
          </p>
        </Col>
      </Row>

      {error && <Alert variant="danger" dismissible onClose={() => setError(null)}>{error}</Alert>}
      {success && <Alert variant="success" dismissible onClose={() => setSuccess(null)}>{success}</Alert>}

      <Card>
        <Card.Body>
          <Form onSubmit={handleSign}>
            <Form.Group className="mb-3">
              <Form.Label>Files to Sign</Form.Label>
              <Form.Control
                type="file"
                multiple
                onChange={handleFileChange}
                accept=".exe,.dll,.ocx,.sys,.msi,.cab,.cat,.ps1,.psm1,.psd1,.js,.vbs,.wsf"
              />
              {files.length > 0 && (
                <ListGroup className="mt-2">
                  {files.map((file, index) => (
                    <ListGroupItem key={index} action>
                      {file.name} ({(file.size / 1024).toFixed(1)} KB)
                      <Button variant="outline-danger" size="sm" onClick={() => removeFile(index)} className="float-end">
                        Remove
                      </Button>
                    </ListGroupItem>
                  ))}
                </ListGroup>
              )}
              <Form.Text>Only files that can hold an Authenticode signature will be signed.</Form.Text>
            </Form.Group>

            <Form.Group className="mb-3">
              <Form.Label>Certificate (.pfx)</Form.Label>
              <Form.Select
                value={selectedCert}
                onChange={(e) => {
                  setSelectedCert(e.target.value);
                  if (e.target.value !== UPLOAD_OPTION) {
                    setPfxFile(null);
                  }
                }}
                disabled={loadingCerts}
              >
                {storedCerts.map((cert) => (
                  <option key={cert.name} value={cert.name}>
                    {cert.common_name ? `${cert.common_name} (${cert.name})` : cert.name}
                    {cert.expires_in_days !== undefined ? ` — ${cert.expires_in_days} days left` : ""}
                  </option>
                ))}
                <option value={UPLOAD_OPTION}>Upload a .pfx file...</option>
              </Form.Select>
              {selectedCert !== UPLOAD_OPTION && selectedCertDetails && (
                <Form.Text className="text-muted">
                  {selectedCertDetails.thumbprint
                    ? `Thumbprint: ${selectedCertDetails.thumbprint}`
                    : `Using stored certificate: ${selectedCertDetails.name}`}
                  {selectedCertDetails.valid_until
                    ? ` • Valid until ${new Date(selectedCertDetails.valid_until).toLocaleDateString()}`
                    : ""}
                </Form.Text>
              )}
              {selectedCert === UPLOAD_OPTION && !loadingCerts && storedCerts.length === 0 && (
                <Form.Text className="text-muted">
                  No stored self-signed certificates found.{" "}
                  <Link to="/certificates">Create one on the Certificates page</Link> or upload a .pfx below.
                </Form.Text>
              )}
            </Form.Group>

            {selectedCert === UPLOAD_OPTION && (
              <Form.Group className="mb-3">
                <Form.Label>Upload Certificate (.pfx)</Form.Label>
                <Form.Control
                  type="file"
                  accept=".pfx,.p12"
                  required
                  onChange={handlePfxChange}
                />
              </Form.Group>
            )}

            <Form.Group className="mb-3">
              <Form.Label>Password</Form.Label>
              <Form.Control
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
              <Form.Text>Windows requires a password-protected PKCS#12 file.</Form.Text>
            </Form.Group>

            <Form.Group className="mb-3">
              <Form.Label>Timestamp Server (optional)</Form.Label>
              <Form.Control
                type="text"
                placeholder="http://timestamp.digicert.com"
                value={timestampUrl}
                onChange={(e) => setTimestampUrl(e.target.value)}
              />
              <Form.Text>A timestamp makes the signature outlive the certificate expiry.</Form.Text>
            </Form.Group>

            <Form.Group className="mb-3">
              <Form.Label>Output Mode</Form.Label>
              <Form.Check
                inline
                label="In place (replace original)"
                type="radio"
                name="output_mode"
                value="in_place"
                checked={outputMode === "in_place"}
                onChange={() => setOutputMode("in_place")}
              />
              <Form.Check
                inline
                label="Into a copy in storage (download)"
                type="radio"
                name="output_mode"
                value="storage"
                checked={outputMode === "storage"}
                onChange={() => setOutputMode("storage")}
              />
            </Form.Group>

            <Button type="submit" variant="primary" disabled={loading}>
              {loading ? <Spinner as="span" size="sm" animation="border" /> : "Sign Selected Files"}
            </Button>
          </Form>
        </Card.Body>
      </Card>

      {results.length > 0 && (
        <Card className="mt-4">
          <Card.Header>Signing Results</Card.Header>
          <Card.Body>
            <Table striped bordered hover>
              <thead>
                <tr>
                  <th>Source File</th>
                  <th>Status</th>
                  <th>Download</th>
                </tr>
              </thead>
              <tbody>
                {results.map((file, index) => (
                  <tr key={index}>
                    <td>{file.source}</td>
                    <td>
                      {file.succeeded ? (
                        <Badge variant="success">Signed</Badge>
                      ) : (
                        <Badge variant="danger">Failed</Badge>
                      )}
                    </td>
                    <td>
                      {file.succeeded && file.download_url ? (
                        <Button variant="outline-primary" size="sm" onClick={() => handleDownload(file.signed_file)}>
                          Download
                        </Button>
                      ) : (
                        <span className="text-muted">{file.error || "-"}</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </Card.Body>
        </Card>
      )}
    </Container>
  );
}