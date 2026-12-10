import { useState } from "react";

const API = "http://127.0.0.1:8000";

async function getJson(response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || "Something went wrong");
  }
  return data;
}

async function uploadPdf(file) {
  const form = new FormData();
  form.append("file", file);
  const upload = await getJson(
    await fetch(`${API}/documents`, { method: "POST", body: form })
  );
  if (upload.needs_ocr) {
    throw new Error(
      `"${file.name}" looks like a scanned PDF with no text. Scanned files are not supported yet.`
    );
  }
  return upload;
}

// Shows the words that triggered a flag highlighted (they arrive as >>word<<)
function Evidence({ text }) {
  if (!text) return null;
  const parts = text.split(/(>>.*?<<)/g);
  return (
    <blockquote>
      {parts.map((part, i) =>
        part.startsWith(">>") ? (
          <mark key={i}>{part.slice(2, -2)}</mark>
        ) : (
          <span key={i}>{part}</span>
        )
      )}
    </blockquote>
  );
}



function AnalyzePage() {
  const [docId, setDocId] = useState(null);
  const [filename, setFilename] = useState("");
  const [report, setReport] = useState(null);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleUpload(event) {
    const file = event.target.files[0];
    if (!file) return;

    setError("");
    setReport(null);
    setAnswer(null);
    setDocId(null);
    setLoading(true);

    try {
      const upload = await uploadPdf(file);
      const data = await getJson(
        await fetch(`${API}/documents/${upload.doc_id}/report`)
      );
      setDocId(upload.doc_id);
      setFilename(file.name);
      setReport(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleAsk(event) {
    event.preventDefault();
    if (!question.trim() || !docId) return;

    setError("");
    try {
      const data = await getJson(
        await fetch(
          `${API}/documents/${docId}/ask?question=${encodeURIComponent(question)}`
        )
      );
      setAnswer(data);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <>
      <section className="card">
        <h2>1. Upload</h2>
        <input type="file" accept=".pdf,.docx,.txt,.md,.csv,.log,.html,.htm,.png,.jpg,.jpeg,.tif,.tiff,.bmp,.webp" onChange={handleUpload} />
        {loading && <p>Analyzing...</p>}
        {error && <p className="error">{error}</p>}
      </section>

      {report && (
        <>
          <section className="card">
            <h2>2. Risk report: {filename}</h2>
            <div className="counts">
              <span className="badge High">
                High: {report.summary.counts.High}
              </span>
              <span className="badge Medium">
                Medium: {report.summary.counts.Medium}
              </span>
              <span className="badge Low">
                Low: {report.summary.counts.Low}
              </span>
            </div>
            <p className="muted">{report.summary.status}</p>

            {report.findings.length === 0 && (
              <p>No risks were flagged by the current rules.</p>
            )}

            {report.findings.map((f, i) => (
              <div className="finding" key={i}>
                <span className={`badge ${f.level}`}>{f.level}</span>
                <strong> {f.where}</strong>
                <p>{f.what}</p>
                <p>
                  <em>Why it matters:</em> {f.why_it_matters}
                </p>
                <p>
                  <em>What to check:</em> {f.what_to_check}
                </p>
                <Evidence text={f.evidence} />
              </div>
            ))}
          </section>

          <section className="card">
            <h2>3. Ask a question</h2>
            <form onSubmit={handleAsk} className="ask">
              <input
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="e.g. What are the payment terms?"
              />
              <button type="submit">Ask</button>
            </form>

            {answer && !answer.found && (
              <p>Nothing relevant was found in this document.</p>
            )}
            {answer &&
              answer.matches.map((m, i) => (
                <div className="finding" key={i}>
                  <strong>
                    Page {m.page}, clause {m.clause}: {m.title}
                  </strong>
                  <blockquote>{m.text}</blockquote>
                </div>
              ))}
          </section>
        </>
      )}
    </>
  );
}



function Change({ change }) {
  return (
    <span className="change">
      <del>{change.from || "(nothing)"}</del> {"→"}{" "}
      <ins>{change.to || "(removed)"}</ins>
    </span>
  );
}

function ClauseBox({ item }) {
  return (
    <div className="finding">
      <strong>
        Page {item.page}, clause {item.clause}: {item.title}
      </strong>
      <blockquote>{item.text}</blockquote>
    </div>
  );
}

function ComparePage() {
  const [oldFile, setOldFile] = useState(null);
  const [newFile, setNewFile] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleCompare() {
    if (!oldFile || !newFile) {
      setError("Please choose both files.");
      return;
    }
    setError("");
    setResult(null);
    setLoading(true);
    try {
      const oldDoc = await uploadPdf(oldFile);
      const newDoc = await uploadPdf(newFile);
      const data = await getJson(
        await fetch(
          `${API}/compare?old_id=${oldDoc.doc_id}&new_id=${newDoc.doc_id}`
        )
      );
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  const s = result?.summary;

  return (
    <>
      <section className="card">
        <h2>Compare two versions</h2>
        <div className="cols">
          <div>
            <label>Old version</label>
            <input
              type="file"
             accept=".pdf,.docx,.txt,.md,.csv,.log,.html,.htm,.png,.jpg,.jpeg,.tif,.tiff,.bmp,.webp"
              onChange={(e) => setOldFile(e.target.files[0] || null)}
            />
          </div>
          <div>
            <label>New version</label>
            <input
              type="file"
             accept=".pdf,.docx,.txt,.md,.csv,.log,.html,.htm,.png,.jpg,.jpeg,.tif,.tiff,.bmp,.webp"
              onChange={(e) => setNewFile(e.target.files[0] || null)}
            />
          </div>
        </div>
        <button className="primary" onClick={handleCompare} disabled={loading}>
          {loading ? "Comparing..." : "Compare"}
        </button>
        {error && <p className="error">{error}</p>}
      </section>

      {result && (
        <>
          <section className="card">
            <h2>Summary</h2>
            <p className="muted">
              {result.old_filename} → {result.new_filename}
            </p>
            <div className="counts">
              <span className="badge Added">Added: {s.added}</span>
              <span className="badge Removed">Removed: {s.removed}</span>
              <span className="badge Changed">Changed: {s.modified}</span>
              <span className="badge Same">Unchanged: {s.unchanged}</span>
            </div>
            <div className="counts spaced">
              <span className="badge High">New risks: {s.new_risks}</span>
              <span className="badge Low">
                Resolved risks: {s.resolved_risks}
              </span>
            </div>
            <p className="muted">{s.status}</p>
          </section>

          {(result.new_risks.length > 0 || result.resolved_risks.length > 0) && (
            <section className="card">
              <h2>Risk changes</h2>
              {result.new_risks.map((r, i) => (
                <p key={"n" + i}>
                  <span className={`badge ${r.level}`}>New: {r.level}</span>{" "}
                  {r.reason}
                </p>
              ))}
              {result.resolved_risks.map((r, i) => (
                <p key={"r" + i}>
                  <span className="badge Low">Resolved</span> {r.reason}
                </p>
              ))}
            </section>
          )}

          {result.modified.length > 0 && (
            <section className="card">
              <h2>Changed clauses</h2>
              {result.modified.map((m, i) => (
                <div className="finding" key={i}>
                  <span className="badge Changed">Changed</span>
                  <strong> {m.title}</strong>

                  <p>
                    {m.word_changes.map((c, k) => (
                      <Change change={c} key={k} />
                    ))}
                  </p>
                  {m.business_impact.map((note, k) => (
                    <p key={k}>
                      <em>Impact:</em> {note}
                    </p>
                  ))}

                  <div className="cols">
                    <div>
                      <small>
                        Old (page {m.old.page}, clause {m.old.clause})
                      </small>
                      <blockquote className="oldbox">{m.old.text}</blockquote>
                    </div>
                    <div>
                      <small>
                        New (page {m.new.page}, clause {m.new.clause})
                      </small>
                      <blockquote className="newbox">{m.new.text}</blockquote>
                    </div>
                  </div>
                </div>
              ))}
            </section>
          )}

          {result.added.length > 0 && (
            <section className="card">
              <h2>Added clauses</h2>
              {result.added.map((a, i) => (
                <ClauseBox item={a} key={i} />
              ))}
            </section>
          )}

          {result.removed.length > 0 && (
            <section className="card">
              <h2>Removed clauses</h2>
              {result.removed.map((r, i) => (
                <ClauseBox item={r} key={i} />
              ))}
            </section>
          )}
        </>
      )}
    </>
  );
}



export default function App() {
  const [tab, setTab] = useState("analyze");

  return (
    <div className="page">
      <h1>Contract Analyzer</h1>
      <p className="muted">
        Flags come from simple rules and always need human review. They are not
        legal advice.
      </p>

      <div className="tabs">
        <button
          className={tab === "analyze" ? "tab active" : "tab"}
          onClick={() => setTab("analyze")}
        >
          Analyze
        </button>
        <button
          className={tab === "compare" ? "tab active" : "tab"}
          onClick={() => setTab("compare")}
        >
          Compare versions
        </button>
      </div>

      <div hidden={tab !== "analyze"}>
        <AnalyzePage />
      </div>
      <div hidden={tab !== "compare"}>
        <ComparePage />
      </div>
    </div>
  );
}