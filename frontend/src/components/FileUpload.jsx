import { useRef, useState } from "react";
import { uploadFile } from "../api";

export default function FileUpload({ sessionId, onUploaded }) {
  const inputRef = useRef(null);
  const [uploading, setUploading] = useState(false);
  const [uploaded, setUploaded] = useState([]);

  async function handleFiles(e) {
    const files = Array.from(e.target.files);
    if (!files.length) return;
    setUploading(true);
    for (const file of files) {
      try {
        const result = await uploadFile(sessionId, file);
        setUploaded((prev) => [...prev, result.filename]);
        onUploaded(result);
      } catch (err) {
        console.error("Upload error", err);
      }
    }
    setUploading(false);
    e.target.value = "";
  }

  return (
    <div className="file-upload">
      <button
        className="upload-btn"
        onClick={() => inputRef.current?.click()}
        disabled={uploading}
      >
        {uploading ? "Caricamento…" : "📎 Carica Excel"}
      </button>
      <input
        ref={inputRef}
        type="file"
        accept=".xlsx,.xls"
        multiple
        style={{ display: "none" }}
        onChange={handleFiles}
      />
      {uploaded.length > 0 && (
        <ul className="uploaded-list">
          {uploaded.map((f) => (
            <li key={f}>✅ {f}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
