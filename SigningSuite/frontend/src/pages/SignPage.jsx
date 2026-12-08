import { useState, useEffect } from "react";
import {
  Container, Row, Col, Card, Form, Button, Table, Alert,
  ListGroup, ListGroupItem, Spinner, Badge,
} from "react-bootstrap";
import { signFiles, downloadSignedFile } from "../api";

export default function SignPage() {
  const [files, setFiles] = useState([]);
  const [pfxFile, setPfxFile] = useState(null);
  const [password, setPassword] = useState("");
  const [timestampUrl, setTimestampUrl] = useState("");
  const [outputMode, setOutputMode] = useState("in_place");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [results, setResults] = useState([]);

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

    if (!pfxFile) {
      setError("Choose a .pfx certificate file.");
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
    formData.append("pfx_file", pfxFile);
    formData.append("password", password);
    if (timestampUrl) formData.append("timestamp_url", timestampUrl);
    formData.append("output_folder", outputMode);

    try {
      const response = await signFiles(formData);
      setSuccess(response.data.summary || "Signing complete.");
      setResults(response.data.files || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Signing failed.");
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
              <Form.Control
                type="file"
                accept=".pfx,.p12"
                required
                onChange={handlePfxChange}
              />
            </Form.Group>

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