import React, { useState, useEffect } from 'react';
import { api } from '../../lib/api';
import { DocumentRead, IndexRead } from '../../types/api';
import { StatusBadge } from '../../components/status-badge';
import { Upload, FileText, Trash2, RefreshCw } from 'lucide-react';

interface PdfUploaderProps {
  caseId: string;
  onCorpusReady?: () => void;
}

export const PdfUploader: React.FC<PdfUploaderProps> = ({ caseId, onCorpusReady }) => {
  const [documents, setDocuments] = useState<DocumentRead[]>([]);
  const [indexStatus, setIndexStatus] = useState<string>('UPLOADED');
  const [loading, setLoading] = useState(false);
  const [phase, setPhase] = useState<'idle' | 'uploading' | 'indexing'>('idle');
  const [isDragging, setIsDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadDocuments = async (notifyReady = false) => {
    try {
      const docs = await api.listDocuments(caseId);
      setDocuments(docs);
      const idx = await api.getIndexStatus(caseId);
      setIndexStatus(idx.status);
      if (notifyReady && onCorpusReady) {
        onCorpusReady();
      }
    } catch (err: any) {
      console.error(err);
    }
  };

  useEffect(() => {
    if (caseId) {
      loadDocuments(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [caseId]);

  const handleIndexCorpus = async () => {
    setLoading(true);
    setPhase('indexing');
    setError(null);
    try {
      const res: IndexRead = await api.startIndex(caseId);
      setIndexStatus(res.status);
      setDocuments(res.documents);
      if (onCorpusReady) {
        onCorpusReady();
      }
    } catch (err: any) {
      setError(err.message || 'Indexing failed');
      await loadDocuments(true);
    } finally {
      setLoading(false);
      setPhase('idle');
    }
  };

  const processFiles = async (fileList: File[]) => {
    if (fileList.length === 0) return;
    setLoading(true);
    setPhase('uploading');
    setError(null);
    try {
      await api.uploadDocuments(caseId, fileList);
      await loadDocuments(false);
      // Automatically index immediately after upload
      setPhase('indexing');
      const res: IndexRead = await api.startIndex(caseId);
      setIndexStatus(res.status);
      setDocuments(res.documents);
      if (onCorpusReady) {
        onCorpusReady();
      }
    } catch (err: any) {
      setError(err.message || 'Upload or automatic indexing failed');
      await loadDocuments(true);
    } finally {
      setLoading(false);
      setPhase('idle');
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;
    await processFiles(Array.from(files));
    e.target.value = '';
  };

  const handleDrop = async (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    if (loading) return;
    const files = Array.from(e.dataTransfer.files).filter(
      (f) => f.type === 'application/pdf' || f.name.toLowerCase().endsWith('.pdf')
    );
    if (files.length === 0) {
      setError('Please drop valid PDF files only.');
      return;
    }
    await processFiles(files);
  };

  const handleDeleteDoc = async (docId: string) => {
    setError(null);
    try {
      await api.deleteDocument(docId);
      await loadDocuments(true);
    } catch (err: any) {
      setError(err.message || 'Failed to delete document');
    }
  };

  return (
    <div className="bg-card p-6 rounded-xl border border-border shadow-card space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-bold text-foreground">Evidence Documents (PDF)</h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            Drop or select PDF files — they are uploaded and indexed automatically (with OCR fallback for scanned PDFs).
          </p>
        </div>
        <StatusBadge
          status={loading ? 'INDEXING' : indexStatus}
          label={
            phase === 'uploading'
              ? 'Uploading...'
              : phase === 'indexing'
              ? 'Indexing...'
              : indexStatus
          }
        />
      </div>

      {error && (
        <div
          role="alert"
          className="p-3 bg-conflict/10 border border-conflict/30 text-conflict text-xs rounded-lg font-medium"
        >
          {error}
        </div>
      )}

      <div
        onDragOver={(e) => {
          e.preventDefault();
          if (!loading) setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        className={`border-2 border-dashed rounded-xl p-8 text-center transition-colors ${
          isDragging
            ? 'border-primary bg-primary/5'
            : 'border-border bg-background/40 hover:border-primary/60'
        }`}
      >
        <input
          type="file"
          multiple
          accept="application/pdf"
          onChange={handleFileUpload}
          disabled={loading}
          className="hidden"
          id="pdf-upload-input"
        />
        <label
          htmlFor="pdf-upload-input"
          className={`flex flex-col items-center gap-2 ${
            loading ? 'cursor-wait opacity-70' : 'cursor-pointer'
          }`}
        >
          {loading ? (
            <RefreshCw className="w-7 h-7 text-primary animate-spin" aria-hidden="true" />
          ) : (
            <Upload className="w-7 h-7 text-evidence" aria-hidden="true" />
          )}
          <span className="text-sm font-semibold text-foreground">
            {phase === 'uploading'
              ? 'Uploading PDF evidence...'
              : phase === 'indexing'
              ? 'Indexing case corpus automatically...'
              : 'Click or drag PDF evidence files here'}
          </span>
          <span className="text-xs text-muted-foreground">
            Supports multi-PDF upload &bull; Automatically indexed on upload
          </span>
        </label>
      </div>

      {documents.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-bold text-muted-foreground uppercase tracking-wider">
              Uploaded Documents ({documents.length})
            </h4>
            <button
              type="button"
              onClick={handleIndexCorpus}
              disabled={loading}
              className="px-3 py-1.5 bg-surface-muted text-foreground border border-border text-xs font-semibold rounded-lg hover:bg-border/60 disabled:opacity-50 inline-flex items-center gap-1.5 transition-colors"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              <span>{loading ? 'Indexing...' : 'Re-index Corpus'}</span>
            </button>
          </div>
          <div className="divide-y divide-border border border-border rounded-lg overflow-hidden">
            {documents.map((doc) => {
              const name = (doc as any).original_filename || doc.filename || 'Document.pdf';
              const size = (doc as any).byte_size ?? doc.file_size;
              return (
                <div
                  key={doc.id}
                  className="p-3 flex items-center justify-between gap-3 bg-card hover:bg-background/50 transition-colors"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <FileText className="w-4 h-4 text-evidence shrink-0" aria-hidden="true" />
                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-foreground truncate">{name}</p>
                      <p className="text-xs text-muted-foreground tabular-nums">
                        {size ? `${(size / 1024).toFixed(1)} KB` : 'PDF'} &bull; {doc.status}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <StatusBadge status={doc.status} />
                    <button
                      type="button"
                      onClick={() => handleDeleteDoc(doc.id)}
                      className="p-1.5 text-muted-foreground hover:text-conflict rounded-md hover:bg-conflict/10 transition-colors"
                      title="Delete document"
                      aria-label={`Delete ${name}`}
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};
