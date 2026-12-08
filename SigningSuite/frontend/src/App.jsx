import { useState } from "react";
import {
  BrowserRouter as Router,
  Routes,
  Route,
  Link,
} from "react-router-dom";
import { Navbar, Container, Button, Nav } from "react-bootstrap";
import CertificatePage from "./pages/CertificatePage";
import SignPage from "./pages/SignPage";
import VerifyPage from "./pages/VerifyPage";

export default function App() {
  return (
    <Router>
      <Navbar bg="dark" variant="dark" expand="lg">
        <Container>
          <Navbar.Brand as={Link} to="/">
            Signing Suite
          </Navbar.Brand>
          <Navbar.Toggle aria-controls="basic-navbar-nav" />
          <Navbar.Collapse id="basic-navbar-nav">
            <div className="ms-auto">
              <Nav.Link as={Link} to="/certificates">
                Certificates
              </Nav.Link>{" "}
              <Nav.Link as={Link} to="/sign">
                Sign
              </Nav.Link>{" "}
              <Nav.Link as={Link} to="/verify">
                Verify
              </Nav.Link>
            </div>
          </Navbar.Collapse>
        </Container>
      </Navbar>

      <Container className="my-4">
        <Routes>
          <Route path="/certificates" element={<CertificatePage />} />
          <Route path="/sign" element={<SignPage />} />
          <Route path="/verify" element={<VerifyPage />} />
          <Route path="/" element={
            <div className="text-center py-5">
              <h1>Signing Suite</h1>
              <p className="lead">Code signing for Windows executables, accessible from anywhere.</p>
              <div className="mt-4">
                <Button as={Link} to="/certificates" variant="primary" className="me-2">
                  Certificates
                </Button>
                <Button as={Link} to="/sign" variant="success">
                  Sign Files
                </Button>
                <Button as={Link} to="/verify" variant="outline-secondary" className="ms-2">
                  Verify
                </Button>
              </div>
            </div>
          } />
        </Routes>
      </Container>
    </Router>
  );
}