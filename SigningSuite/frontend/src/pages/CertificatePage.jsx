import { useState, useEffect } from "react";
import {
  Container, Row, Col, Card, Form, Button, Table, Alert,
  Modal, Tab, Spinner,
} from "react-bootstrap";
import {
  listCertificates, createCertificate, importCertificate,
  downloadCertificate, deleteCertificate,
} from "../api";

function getErrorMessage(error, fallback) {
  const detail = error.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => (
      typeof item === "string" ? item : item?.msg || fallback
    )).join(" ");
  }
  return fallback;
}

const INITIAL_CREATE_FORM = {
  common_name: "Crazy Rabbit IT Services",
  organization: "Crazy Rabbit IT Services",
  organizational_unit: "Software Development",
  locality: "Williams Lake",
  state: "British Columbia",
  country: "CA",
  email: "",
  certificate_name: "",
  days: 1095,
  key_size: 3072,
  password: "",
};

export default function CertificatePage() {
  const [certs, setCerts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [activeTab, setActiveTab] = useState("create");

  const [createForm, setCreateForm] = useState(INITIAL_CREATE_FORM);

  const [importModal, setImportModal] = useState(false);
  const [importFile, setImportFile] = useState(null);
  const [importPassword, setImportPassword] = useState("");

  useEffect(() => {
    fetchCertificates();
  }, []);

  const fetchCertificates = async () => {
    setLoading(true);
    try {
      const response = await listCertificates();
      setCerts(response.data.certificates || []);
    } catch (err) {
      setError("Failed to load certificates.");
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setLoading(true);

    const formData = new FormData();
    formData.append("common_name", createForm.common_name);
    formData.append("password", createForm.password);
    formData.append("organization", createForm.organization);
    formData.append("organizational_unit", createForm.organizational_unit);
    formData.append("locality", createForm.locality);
    formData.append("state", createForm.state);
    formData.append("country", createForm.country);
    formData.append("email", createForm.email);
    formData.append("certificate_name", createForm.certificate_name);
    formData.append("days", String(createForm.days));
    formData.append("key_size", String(createForm.key_size));

    try {
      const response = await createCertificate(formData);
      setSuccess("Certificate created successfully.");
      setCreateForm(INITIAL_CREATE_FORM);
      await fetchCertificates();
    } catch (err) {
      setError(getErrorMessage(err, "Failed to create certificate."));
    } finally {
      setLoading(false);
    }
  };

  const handleImport = async (e) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setLoading(true);

    const formData = new FormData();
    formData.append("pfx_file", importFile);
    formData.append("password", importPassword);

    try {
      const response = await importCertificate(formData);
      setSuccess("Certificate imported successfully.");
      setImportModal(false);
      setImportFile(null);
      setImportPassword("");
      await fetchCertificates();
    } catch (err) {
      setError(getErrorMessage(err, "Failed to import certificate."));
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = (name) => {
    window.location.href = downloadCertificate(name);
  };

  const handleDelete = async (name) => {
    if (!window.confirm("Delete this certificate and its .crt/.key files?")) return;
    try {
      await deleteCertificate(name);
      await fetchCertificates();
      setSuccess("Certificate deleted.");
    } catch (err) {
      setError("Failed to delete certificate.");
    }
  };

  return (
    <Container>
      <Row className="mb-4">
        <Col>
          <h2>Certificates</h2>
          <p className="text-muted">
            Create a self-signed code-signing certificate, or import a .pfx you already own.
          </p>
        </Col>
      </Row>

      {error && <Alert variant="danger" dismissible onClose={() => setError(null)}>{error}</Alert>}
      {success && <Alert variant="success" dismissible onClose={() => setSuccess(null)}>{success}</Alert>}

      <div className="mt-3">
        <div className="mb-3">
          <Button
            onClick={() => setActiveTab("create")}
            variant={activeTab === "create" ? "primary" : "outline-primary"}
            className="me-2"
          >
            Create Self-Signed Certificate
          </Button>
          <Button
            onClick={() => setActiveTab("import")}
            variant={activeTab === "import" ? "primary" : "outline-primary"}
            className="me-2"
          >
            Import Existing .pfx
          </Button>
          <Button
            onClick={() => setActiveTab("manage")}
            variant={activeTab === "manage" ? "primary" : "outline-primary"}
          >
            Manage Certificates
          </Button>
        </div>

        {activeTab === "create" && (
          <Card className="mt-3">
            <Card.Body>
              <Form onSubmit={handleCreate}>
                <Form.Group className="mb-3">
                  <Form.Label>Common Name (Publisher)</Form.Label>
                  <Form.Control
                    required
                    type="text"
                    placeholder="e.g. My Company Ltd"
                    value={createForm.common_name}
                    onChange={(e) => setCreateForm({ ...createForm, common_name: e.target.value })}
                  />
                  <Form.Text>The publisher name shown on the signed file. Required.</Form.Text>
                </Form.Group>

                <Row className="mb-3">
                  <Col md="6">
                    <Form.Group className="mb-3">
                      <Form.Label>Organization</Form.Label>
                      <Form.Control
                        type="text"
                        placeholder="Optional"
                        value={createForm.organization}
                        onChange={(e) => setCreateForm({ ...createForm, organization: e.target.value })}
                      />
                    </Form.Group>
                  </Col>
                  <Col md="6">
                    <Form.Group className="mb-3">
                      <Form.Label>Organizational Unit</Form.Label>
                      <Form.Control
                        type="text"
                        placeholder="Optional"
                        value={createForm.organizational_unit}
                        onChange={(e) => setCreateForm({ ...createForm, organizational_unit: e.target.value })}
                      />
                    </Form.Group>
                  </Col>
                </Row>

                <Row className="mb-3">
                  <Col md="4">
                    <Form.Group className="mb-3">
                      <Form.Label>City / Locality</Form.Label>
                      <Form.Control
                        type="text"
                        placeholder="e.g. Williams Lake"
                        value={createForm.locality}
                        onChange={(e) => setCreateForm({ ...createForm, locality: e.target.value })}
                      />
                    </Form.Group>
                  </Col>
                  <Col md="4">
                    <Form.Group className="mb-3">
                      <Form.Label>State / Province</Form.Label>
                      <Form.Control
                        type="text"
                        placeholder="e.g. British Columbia"
                        value={createForm.state}
                        onChange={(e) => setCreateForm({ ...createForm, state: e.target.value })}
                      />
                    </Form.Group>
                  </Col>
                  <Col md="4">
                    <Form.Group className="mb-3">
                      <Form.Label>Country (2 letters)</Form.Label>
                      <Form.Control
                        type="text"
                        maxLength="2"
                        placeholder="e.g. CA"
                        value={createForm.country}
                        onChange={(e) => setCreateForm({ ...createForm, country: e.target.value })}
                      />
                    </Form.Group>
                  </Col>
                </Row>

                <Row className="mb-3">
                  <Col md="6">
                    <Form.Group className="mb-3">
                      <Form.Label>Email</Form.Label>
                      <Form.Control
                        type="email"
                        placeholder="Optional"
                        value={createForm.email}
                        onChange={(e) => setCreateForm({ ...createForm, email: e.target.value })}
                      />
                    </Form.Group>
                  </Col>
                  <Col md="6">
                    <Form.Group className="mb-3">
                      <Form.Label>Certificate File Name</Form.Label>
                      <Form.Control
                        type="text"
                        placeholder="Optional (auto-named if blank)"
                        value={createForm.certificate_name}
                        onChange={(e) => setCreateForm({ ...createForm, certificate_name: e.target.value })}
                      />
                      <Form.Text>Saved as &lt;name&gt;.pfx and &lt;name&gt;.crt so multiple certificates stay separate.</Form.Text>
                    </Form.Group>
                  </Col>
                </Row>

                <Row className="mb-3">
                  <Col md="6">
                    <Form.Group className="mb-3">
                      <Form.Label>Valid For (days)</Form.Label>
                      <Form.Control
                        type="number"
                        min="1"
                        max="3650"
                        value={createForm.days}
                        onChange={(e) => setCreateForm({ ...createForm, days: parseInt(e.target.value) || 1095 })}
                      />
                    </Form.Group>
                  </Col>
                  <Col md="6">
                    <Form.Group className="mb-3">
                      <Form.Label>Key Size (bits)</Form.Label>
                      <Form.Select
                        value={String(createForm.key_size)}
                        onChange={(e) => setCreateForm({ ...createForm, key_size: parseInt(e.target.value) })}
                      >
                        <option value="2048">2048</option>
                        <option value="3072">3072</option>
                        <option value="4096">4096</option>
                      </Form.Select>
                    </Form.Group>
                  </Col>
                </Row>

                <Form.Group className="mb-3">
                  <Form.Label>Password</Form.Label>
                  <Form.Control
                    required
                    type="password"
                    placeholder="Required: Windows will not load an unprotected .pfx"
                    value={createForm.password}
                    onChange={(e) => setCreateForm({ ...createForm, password: e.target.value })}
                  />
                  <Form.Text>Windows requires a password-protected PKCS#12 file.</Form.Text>
                </Form.Group>

                <Button type="submit" variant="primary" disabled={loading}>
                  {loading ? <Spinner as="span" size="sm" animation="border" /> : "Create Self-Signed Certificate"}
                </Button>
              </Form>
            </Card.Body>
          </Card>
        )}

        {activeTab === "import" && (
          <Card className="mt-3">
            <Card.Body>
              <p>Import a .pfx or .p12 certificate you already own. The app checks that it carries the code-signing usage.</p>

              <Button variant="outline-secondary" onClick={() => setImportModal(true)} disabled={loading}>
                Import Certificate...
              </Button>

              <Modal show={importModal} onHide={() => setImportModal(false)} centered>
                <Modal.Header closeButton>
                  <Modal.Title>Import Certificate</Modal.Title>
                </Modal.Header>
                <Modal.Body>
                  <Form onSubmit={handleImport}>
                    <Form.Group className="mb-3">
                      <Form.Label>Certificate File</Form.Label>
                      <Form.Control
                        type="file"
                        accept=".pfx,.p12"
                        required
                        onChange={(e) => setImportFile(e.target.files?.[0] || null)}
                      />
                    </Form.Group>
                    <Form.Group className="mb-3">
                      <Form.Label>Password</Form.Label>
                      <Form.Control
                        type="password"
                        required
                        value={importPassword}
                        onChange={(e) => setImportPassword(e.target.value)}
                      />
                    </Form.Group>
                    <Button type="submit" variant="primary" disabled={loading || !importFile || !importPassword}>
                      {loading ? "Importing..." : "Import Certificate"}
                    </Button>
                  </Form>
                </Modal.Body>
              </Modal>
            </Card.Body>
          </Card>
        )}

        {activeTab === "manage" && (
          <Card className="mt-3">
            <Card.Body>
              {loading ? (
                <Spinner animation="border" />
              ) : (
                <Table striped bordered hover>
                  <thead>
                    <tr>
                      <th>Common Name</th>
                      <th>Thumbprint</th>
                      <th>Valid Until</th>
                      <th>Days Left</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {certs.map((cert) => (
                      <tr key={cert.name}>
                        <td>{cert.common_name || cert.subject || cert.name}</td>
                        <td>{cert.thumbprint || "Unavailable"}</td>
                        <td>{cert.valid_until ? new Date(cert.valid_until).toLocaleDateString() : "Unknown"}</td>
                        <td>{cert.expires_in_days ?? "Unknown"}</td>
                        <td>
                          <Button size="sm" variant="outline-primary" onClick={() => handleDownload(cert.name)}>
                            Download .pfx
                          </Button>
                          {" "}
                          <Button size="sm" variant="outline-secondary" onClick={() => handleDownload(cert.name.replace(".pfx", ".crt"))}>
                            Download .crt
                          </Button>
                          {" "}
                          <Button size="sm" variant="outline-danger" onClick={() => handleDelete(cert.name)}>
                            Delete
                          </Button>
                        </td>
                      </tr>
                    ))}
                    {certs.length === 0 && (
                      <tr>
                        <td colSpan="5" className="text-center text-muted">No certificates found. Create or import one above.</td>
                      </tr>
                    )}
                  </tbody>
                </Table>
              )}
            </Card.Body>
          </Card>
        )}
      </div>
    </Container>
  );
}
