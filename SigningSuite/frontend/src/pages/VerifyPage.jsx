import { useState } from "react";
import {
  Container, Row, Col, Card, Form, Button, Table, Alert,
  ListGroup, ListGroupItem, Spinner, Badge,
} from "react-bootstrap";
import { verifyFiles } from "../api";

export default function VerifyPage() {
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [results, setResults] = useState([]);

  const handleFileChange = (e) => {
    const newFiles = Array.from(e.target.files || []);
    setFiles([...files, ...newFiles]);
    e.target.value = "";
  };

  const removeFile = (index) => {
    setFiles(files.filter((_, i) => i !== index));
  };

  const handleVerify = async (e) => {
    e.preventDefault();
    setError(null);
    setResults([]);
    setLoading(true);

    if (!files.length) {
      setError("Add at least one file to verify.");
      setLoading(false);
      return;
    }

    const formData = new FormData();
    files.forEach((file) => formData.append("files", file));

    try {
      const response = await verifyFiles(formData);
      setResults(response.data.files || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Verification failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Container>
      <Row className="mb-4">
        <Col>
          <h2>Verify Signatures</h2>
          <p className="text-muted">
            Upload a file to check its Authenticode signature status. Verification uses osslsigncode on Linux.
            Full Windows-trust verification requires checking the file on a Windows machine.
          </p>
        </Col>
      </Row>

      {error && <Alert variant="danger" dismissible onClose={() => setError(null)}>{error}</Alert>}

      <Card>
        <Card.Body>
          <Form onSubmit={handleVerify}>
            <Form.Group className="mb-3">
              <Form.Label>Files to Verify</Form.Label>
              <Form.Control
                type="file"
                multiple
                onChange={handleFileChange}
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
            </Form.Group>

            <Button type="submit" variant="primary" disabled={loading}>
              {loading ? <Spinner as="span" size="sm" animation="border" /> : "Check Signatures"}
            </Button>
          </Form>
        </Card.Body>
      </Card>

      {results.length > 0 && (
        <Card className="mt-4">
          <Card.Header>Verification Results</Card.Header>
          <Card.Body>
            <Table striped bordered hover>
              <thead>
                <tr>
                  <th>File</th>
                  <th>Status</th>
                  <th>Subject</th>
                  <th>Issuer</th>
                  <th>Valid From</th>
                  <th>Valid Until</th>
                </tr>
              </thead>
              <tbody>
                {results.map((file, index) => (
                  <tr key={index}>
                    <td>{file.file}</td>
                    <td>
                      {file.signed ? (
                        <Badge variant="success">{file.status}</Badge>
                      ) : (
                        <Badge variant="secondary">{file.status}</Badge>
                      )}
                    </td>
                    <td>{file.subject || "-"}</td>
                    <td>{file.issuer || "-"}</td>
                    <td>{file.not_before || "-"}</td>
                    <td>{file.not_after || "-"}</td>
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