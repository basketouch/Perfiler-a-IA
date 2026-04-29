import { useState, useEffect, useRef } from "react";
import { Trash2, FileText, RefreshCw } from "lucide-react";
import { api } from "../api/client.js";

const STATUS_LABELS = {
  ready: { label: "Listo", cls: "status-ready" },
  pending: { label: "En cola", cls: "status-pending" },
  processing: { label: "Procesando…", cls: "status-processing" },
};

function statusInfo(status) {
  if (status?.startsWith("error")) return { label: "Error", cls: "status-error" };
  return STATUS_LABELS[status] || { label: status, cls: "status-pending" };
}

export default function Documents() {
  const [docs, setDocs] = useState([]);
  const [file, setFile] = useState(null);
  const [title, setTitle] = useState("");
  const [uploading, setUploading] = useState(false);
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");
  const fileRef = useRef();

  async function load() {
    try {
      const data = await api.listDocuments();
      setDocs(data);
    } catch (_) {}
  }

  useEffect(() => {
    load();
    const interval = setInterval(() => {
      // Poll while any document is processing
      setDocs((prev) => {
        const hasActive = prev.some(
          (d) => d.status === "processing" || d.status === "pending"
        );
        if (hasActive) load();
        return prev;
      });
    }, 3000);
    return () => clearInterval(interval);
  }, []);

  async function handleUpload(e) {
    e.preventDefault();
    if (!file || !title.trim()) return;
    setError("");
    setSuccess("");
    setUploading(true);
    try {
      await api.uploadDocument(file, title.trim());
      setSuccess("Documento subido. Procesando en segundo plano…");
      setFile(null);
      setTitle("");
      if (fileRef.current) fileRef.current.value = "";
      load();
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  }

  async function handleDelete(id, name) {
    if (!confirm(`¿Eliminar "${name}" y todos sus fragmentos?`)) return;
    try {
      await api.deleteDocument(id);
      load();
    } catch (err) {
      alert(err.message);
    }
  }

  return (
    <div className="docs-page">
      <h1>Documentos</h1>
      <p className="subtitle">Sube PDFs para que el asistente pueda consultarlos</p>

      <div className="upload-card">
        <h2>Subir nuevo documento</h2>
        <form className="upload-form" onSubmit={handleUpload}>
          <input
            type="text"
            placeholder="Título del documento"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            required
          />
          <input
            type="file"
            accept=".pdf"
            ref={fileRef}
            onChange={(e) => setFile(e.target.files[0])}
            required
          />
          <button className="btn-upload" type="submit" disabled={uploading}>
            {uploading ? "Subiendo…" : "Subir PDF"}
          </button>
        </form>
        {success && <div className="success-msg">{success}</div>}
        {error && <div className="error-msg">{error}</div>}
      </div>

      <div className="docs-table-wrap">
        <table className="docs-table">
          <thead>
            <tr>
              <th>Documento</th>
              <th>Archivo</th>
              <th>Estado</th>
              <th>Fragmentos</th>
              <th>Subido</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {docs.length === 0 && (
              <tr>
                <td colSpan={6} className="empty-table">
                  No hay documentos cargados todavía
                </td>
              </tr>
            )}
            {docs.map((doc) => {
              const { label, cls } = statusInfo(doc.status);
              const isActive = doc.status === "processing" || doc.status === "pending";
              return (
                <tr key={doc.id}>
                  <td>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <FileText size={15} color="#4f9cf9" />
                      {doc.title}
                    </div>
                  </td>
                  <td style={{ color: "#888", fontSize: 12 }}>{doc.file_name}</td>
                  <td>
                    <span className={`status-badge ${cls}`}>
                      {isActive && <RefreshCw size={10} />}
                      {label}
                    </span>
                  </td>
                  <td>{doc.chunk_count ?? "—"}</td>
                  <td style={{ color: "#888", fontSize: 12 }}>
                    {doc.uploaded_at ? new Date(doc.uploaded_at).toLocaleDateString("es-ES") : "—"}
                  </td>
                  <td>
                    <button
                      className="delete-btn"
                      onClick={() => handleDelete(doc.id, doc.title)}
                      title="Eliminar"
                    >
                      <Trash2 size={15} />
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
