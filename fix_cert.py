content = '''import { useState, useEffect } from "react";
import {
  Container, Row, Col, Card, Form, Button, Table, Alert,
  Modal, Tab, Spinner,
} from "react-bootstrap";
import {
  listCertificates, createCertificate, importCertificate,
  downloadCertificate, deleteCertificate,
} from "../api";

export default function CertificatePage() {
  const [certs, setCerts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [activeTab, setActiveTab] = useState("create");

  const [createForm, setCreateForm] = useState({
    common_name: "Signing Suite",
    organization: "",
    organizational_unit: "",
    country: "",
    days: 1095,
    key_size: 3072,
    password: "",
  });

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
    formData.append("country", createForm.country);
    formData.append("days", String(createForm.days));
    formData.append("key_size", String(createForm.key_size));

    try {
      const response = await createCertificate(formData);
      setSuccess("Certificate created successfully.");
      setCreateForm({
        common_name: "Signing Suite", organization: "", organizational_unit: "",
        country: "", days: 1095, key_size: 3072, password: "",
      });
      await fetchCertificates();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to create certificate.");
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
      setError(err.response?.data?.detail || "Failed to import certificate.");
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = (name) => {
    window.location.href = downloadCertificate(name);
  };

content += '''
      {error && <Alert variant="danger" dismissible onClose={() => setError(null)}>{error}</Alert>}
      {success && <Alert variant="success" dismissible onClose={() => setSuccess(null)}>{success}</Alert>}