import { useRef, useState, type DragEvent } from "react";
import { ACCEPT_ATTRIBUTE } from "../../lib/files";
import { Spinner } from "../common/Alert";
import { Icon } from "../common/Icon";

export function CvUploader({
  busy,
  maxFileMb,
  maxFilesPerUpload,
  onFiles,
}: {
  busy: boolean;
  maxFileMb: number;
  maxFilesPerUpload: number;
  onFiles: (files: File[]) => void;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);
    if (busy) return;
    const files = Array.from(event.dataTransfer.files);
    if (files.length) onFiles(files);
  };

  return (
    <div
      className={`dropzone${dragging ? " dropzone--active" : ""}${busy ? " dropzone--busy" : ""}`}
      onDragOver={(e) => {
        e.preventDefault();
        if (!busy) setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
    >
      <Icon name="upload" size={30} className="dropzone__icon" />
      <p className="dropzone__title">Drag and drop CV files here</p>
      <p className="dropzone__or">or</p>
      <button type="button" className="btn btn--primary" onClick={() => inputRef.current?.click()} disabled={busy}>
        Choose CV files
      </button>
      <input
        ref={inputRef}
        id="cv-file-input"
        type="file"
        multiple
        accept={ACCEPT_ATTRIBUTE}
        className="visually-hidden"
        tabIndex={-1}
        aria-hidden="true"
        onChange={(e) => {
          const files = Array.from(e.target.files ?? []);
          e.target.value = ""; // allow choosing the same file again
          if (files.length) onFiles(files);
        }}
      />
      <p className="dropzone__limits">
        PDF (with selectable text), DOCX or TXT · up to {maxFileMb} MB each · up to {maxFilesPerUpload} files at a time
      </p>
      {busy && <Spinner label="Uploading and extracting text on the TRACE server…" />}
    </div>
  );
}
