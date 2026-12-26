import { useState } from "react";
import axios from "axios";
import {
  AlertTriangle,
  CheckCircle,
  Search,
  Server,
  Activity,
  SearchCheck,
} from "lucide-react";
import "./App.css";

function formatEvidenceValue(value) {
  if (value === null || value === undefined) {
    return "Not available";
  }

  if (typeof value === "object") {
    return JSON.stringify(value, null, 2);
  }

  return String(value);
}

function App() {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [mode, setMode] = useState("deterministic");

  const [incident, setIncident] = useState({
    incident_id: "INC-001",
    service: "payment-api",
    severity: "HIGH",
    started_at: "2026-09-22T10:30",
    symptoms:
      "API latency increased\nHTTP 500 errors increased\nDatabase connections increased",
    affected_services: "payment-api\norders-api\npostgres-db",
    description:
      "Payment API experiencing elevated latency and errors.",
  });

  // This field contains only explicitly supplied observations.
  // An empty object intentionally prevents scenario-based simulation.
  const [evidenceProfile, setEvidenceProfile] = useState("[]");

  const updateIncident = (field, value) => {
    setIncident((previous) => ({
      ...previous,
      [field]: value,
    }));
  };

  const investigateIncident = async () => {
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      let parsedEvidence;

      try {
        parsedEvidence = JSON.parse(evidenceProfile);
      } catch {
        throw new Error("Observed evidence must contain valid JSON.");
      }

      if (!Array.isArray(parsedEvidence)) {
        throw new Error("Observed evidence must be a JSON array.");
      }

      const requiredEvidenceFields = [
        "evidence_id",
        "source",
        "metric",
        "value",
        "description",
      ];

      parsedEvidence.forEach((item, index) => {
        if (
          item === null ||
          Array.isArray(item) ||
          typeof item !== "object"
        ) {
          throw new Error(
            `Evidence item ${index + 1} must be a JSON object.`
          );
        }

        const missingFields = requiredEvidenceFields.filter(
          (field) => !(field in item)
        );

        if (missingFields.length > 0) {
          throw new Error(
            `Evidence item ${index + 1} is missing: ${missingFields.join(", ")}.`
          );
        }

        if (
          item.strength !== undefined &&
          !["weak", "moderate", "strong"].includes(item.strength)
        ) {
          throw new Error(
            `Evidence item ${index + 1} has an invalid strength. Use weak, moderate, or strong.`
          );
        }
      });

      const symptoms = incident.symptoms
        .split("\n")
        .map((item) => item.trim())
        .filter(Boolean);

      const affectedServices = incident.affected_services
        .split("\n")
        .map((item) => item.trim())
        .filter(Boolean);

      if (
        !incident.incident_id.trim() ||
        !incident.service.trim() ||
        !incident.started_at ||
        !incident.description.trim() ||
        symptoms.length === 0 ||
        affectedServices.length === 0
      ) {
        throw new Error(
          "Please complete all required incident fields and provide at least one symptom and affected service."
        );
      }

      const payload = {
        incident_id: incident.incident_id.trim(),
        service: incident.service.trim(),
        severity: incident.severity,
        started_at: new Date(incident.started_at).toISOString(),
        symptoms,
        affected_services: affectedServices,
        description: incident.description.trim(),
        evidence: parsedEvidence,
      };

      const endpoint =
        mode === "llm"
          ? "/api/v1/customer/investigate/llm"
          : "/api/v1/customer/investigate";

      const response = await axios.post(endpoint, payload);
      setResult(response.data);
    } catch (err) {
      console.error("Investigation error:", err);

      if (err.response) {
        const detail = err.response.data?.detail;
        setError(
          `API error: ${err.response.status} - ${
            typeof detail === "string"
              ? detail
              : err.response.statusText || "Request failed"
          }`
        );
      } else {
        setError(
          err.message ||
            "Could not connect to the CloudScientist API. Make sure FastAPI is running."
        );
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app">

      {/* ==================================================
          HEADER
      ================================================== */}

      <header className="header">
        <div>
          <h1>CloudScientist</h1>

          <p>
            Evidence-driven cloud incident investigation
          </p>
        </div>

        <div className="status">
          <span className="status-dot"></span>
          {loading ? "Investigation Running" : result ? "Results Available" : "Dashboard Ready"}
        </div>
      </header>

      {/* ==================================================
          INCIDENT CONFIGURATION
      ================================================== */}

      <section className="incident-card">
        <div className="section-title">
          <AlertTriangle size={22} />
          <h2>Investigation Configuration</h2>
        </div>

        <div className="incident-grid">
          <label className="form-field">
            Incident ID
            <input
              type="text"
              value={incident.incident_id}
              onChange={(event) => updateIncident("incident_id", event.target.value)}
              required
            />
          </label>

          <label className="form-field">
            Service
            <input
              type="text"
              value={incident.service}
              onChange={(event) => updateIncident("service", event.target.value)}
              required
            />
          </label>

          <label className="form-field">
            Severity
            <select
              value={incident.severity}
              onChange={(event) => updateIncident("severity", event.target.value)}
            >
              <option value="LOW">LOW</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="HIGH">HIGH</option>
              <option value="CRITICAL">CRITICAL</option>
            </select>
          </label>

          <label className="form-field">
            Incident start
            <input
              type="datetime-local"
              value={incident.started_at}
              onChange={(event) => updateIncident("started_at", event.target.value)}
              required
            />
          </label>
        </div>

        <label className="form-field">
          Description
          <textarea
            rows={3}
            value={incident.description}
            onChange={(event) => updateIncident("description", event.target.value)}
            required
          />
        </label>

        <label className="form-field">
          Symptoms (one per line)
          <textarea
            rows={4}
            value={incident.symptoms}
            onChange={(event) => updateIncident("symptoms", event.target.value)}
            required
          />
        </label>

        <label className="form-field">
          Affected services (one per line)
          <textarea
            rows={3}
            value={incident.affected_services}
            onChange={(event) => updateIncident("affected_services", event.target.value)}
            required
          />
        </label>

        <label className="form-field">
          Observed evidence records (JSON array)
          <textarea
            rows={7}
            value={evidenceProfile}
            onChange={(event) => setEvidenceProfile(event.target.value)}
            spellCheck={false}
            className="evidence-json-input"
          />
          <small>
            Supply explicitly observed telemetry as an array of evidence
            records. Use [] when no telemetry is available. Each record
            requires evidence_id, source, metric, value, and description.
            timestamp is optional; strength can be weak, moderate, or strong.
            Incident descriptions are not verified telemetry.
          </small>
        </label>

        <div className="section-title">
          <Activity size={20} />
          <h3>Investigation Engine</h3>
        </div>

        <label className="form-field">
          Investigation mode
          <select value={mode} onChange={(event) => setMode(event.target.value)}>
            <option value="deterministic">Deterministic Investigation</option>
            <option value="llm">LLM-Assisted Investigation (Amazon Bedrock)</option>
          </select>
        </label>

        {mode === "llm" && (
          <p className="form-note">
            LLM-assisted investigations call Amazon Bedrock and may incur AWS
            usage charges.
          </p>
        )}

        <button
          className="investigate-button"
          onClick={investigateIncident}
          disabled={loading}
          type="button"
        >
          <Search size={18} />
          {loading ? "Investigating..." : "Run Investigation"}
        </button>

        <div className="active-incident-summary">
          <h3>Current Incident</h3>
          <div className="incident-grid">
            <div>
              <span>Incident ID</span>
              <strong>{incident.incident_id || "Not set"}</strong>
            </div>
            <div>
              <span>Service</span>
              <strong>{incident.service || "Not set"}</strong>
            </div>
            <div>
              <span>Severity</span>
              <strong className={`severity-${incident.severity.toLowerCase()}`}>
                {incident.severity}
              </strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {loading
                  ? "Investigating"
                  : result
                    ? "Investigation Complete"
                    : "Ready"}
              </strong>
            </div>
          </div>

          <div className="symptoms">
            <h3>Configured Symptoms</h3>
            <ul>
              {incident.symptoms
                .split("\n")
                .map((item) => item.trim())
                .filter(Boolean)
                .map((symptom, index) => (
                  <li key={`${index}-${symptom}`}>{symptom}</li>
                ))}
            </ul>
          </div>
        </div>
      </section>

      {/* ==================================================
          ERROR
      ================================================== */}

      {error && (
        <div className="error-card">
          <AlertTriangle size={20} />

          <span>{error}</span>
        </div>
      )}

      {/* ==================================================
          INVESTIGATION RESULTS
      ================================================== */}

      {result && (
        <>
          {/* ==================================================
              SUMMARY
          ================================================== */}

          <section className="summary-card">

            <div className="section-title">
              <CheckCircle size={22} />

              <h2>
                Investigation Summary
              </h2>
            </div>

            <p>{result.summary}</p>

          </section>

          {/* ==================================================
              EVIDENCE
          ================================================== */}

          <section>

            <div className="section-title">
              <Activity size={22} />

              <h2>Evidence</h2>
            </div>

            <div className="evidence-grid">

              {result.evidence &&
                result.evidence.map(
                  (item, index) => (

                    <div
                      className="evidence-card"
                      key={index}
                    >

                      <div className="evidence-source">

                        <Server size={17} />

                        <span>
                          {item.source}
                        </span>

                      </div>

                      <h3>
                        {item.metric}
                      </h3>

                      <p>
                        {item.description}
                      </p>

                      <div className="evidence-value">
                        <strong>Value:</strong>

                        {typeof item.value === "object" && item.value !== null ? (
                          <pre>{formatEvidenceValue(item.value)}</pre>
                        ) : (
                          <span>{formatEvidenceValue(item.value)}</span>
                        )}
                      </div>

                    </div>
                  )
                )}

            </div>

          </section>
          {/* ==================================================
              EVIDENCE TIMELINE
          ================================================== */}

          <section className="timeline-section">
            <div className="section-title">
              <Activity size={22} />
              <h2>Evidence Timeline</h2>
            </div>

            <p className="timeline-explanation">
              Evidence is positioned relative to the incident start only when
              its timestamp is available. Unknown timestamps are not inferred.
            </p>

            <div className="timeline">
              {result.evidence_timeline?.items?.length ? (
                result.evidence_timeline.items.map((item) => {
                  const timestamp = item.evidence?.timestamp;
                  const parsedTimestamp = timestamp
                    ? new Date(timestamp)
                    : null;

                  const hasValidTimestamp =
                    parsedTimestamp !== null &&
                    !Number.isNaN(parsedTimestamp.getTime());

                  const offset = item.minutes_from_incident_start;
                  const hasValidOffset =
                    typeof offset === "number" &&
                    Number.isFinite(offset);

                  const phase = item.phase || "unknown";

                  return (
                    <div
                      className="timeline-item"
                      key={item.evidence.evidence_id}
                    >
                      <div className={`timeline-marker ${phase}`} />

                      <div className="timeline-card">
                        <div className="timeline-header">
                          <strong>{item.evidence.metric}</strong>

                          <span className={`timeline-phase ${phase}`}>
                            {phase.replaceAll("_", " ")}
                          </span>
                        </div>

                        <p>{item.evidence.description}</p>

                        <div className="timeline-meta">
                          <span>
                            {hasValidTimestamp
                              ? parsedTimestamp.toLocaleString()
                              : "Unknown timestamp"}
                          </span>

                          <span>
                            {hasValidOffset
                              ? `${offset > 0 ? "+" : ""}${offset.toFixed(1)} min`
                              : "Relative time unavailable"}
                          </span>
                        </div>
                      </div>
                    </div>
                  );
                })
              ) : (
                <p className="empty-state">
                  No timeline evidence available.
                </p>
              )}
            </div>
          </section>

          {/* ==================================================
              EVIDENCE QUALITY ASSESSMENT
          ================================================== */}

          <section className="quality-section">
            <div className="section-title">
              <SearchCheck size={22} />
              <h2>Evidence Quality Assessment</h2>
            </div>

            <div className="quality-overview">
              <span>Overall Evidence Quality</span>
              <strong className={`quality-level ${result.evidence_quality?.overall_assessment || "unknown"}`}>
                {result.evidence_quality?.overall_assessment || "Unknown"}
              </strong>
            </div>

            <div className="assessment-explanation">
              <strong>What does evidence quality measure?</strong>
              <p>
                Evidence quality evaluates the collected observations based
                on their strength, freshness, and temporal relevance. A
                High rating describes the quality of the available evidence;
                it does not mean that a root cause has been confirmed.
              </p>
            </div>

            <h3 className="quality-subtitle">Individual Evidence Quality</h3>

            <div className="quality-grid">
              {result.evidence_quality?.items?.length ? (
                result.evidence_quality.items.map((item) => (
                  <div className="quality-card" key={item.evidence_id}>
                    <div className="quality-card-header">
                      <strong>{item.evidence_id}</strong>
                      <span>{result.evidence.find(
                        (e) => e.evidence_id === item.evidence_id
                      )?.metric || "Evidence"}</span>
                    </div>

                    <div className="quality-property">
                      <span>Strength</span>
                      <strong className={`quality-level ${item.evidence_strength}`}>
                        {item.evidence_strength}
                      </strong>
                    </div>

                    <div className="quality-property">
                      <span>Freshness</span>
                      <strong className={`quality-level ${item.freshness}`}>
                        {item.freshness}
                      </strong>
                    </div>

                    <div className="quality-property">
                      <span>Temporal Relevance</span>
                      <strong className={`quality-level ${item.temporal_relevance}`}>
                        {item.temporal_relevance}
                      </strong>
                    </div>

                    {item.issues?.length > 0 && (
                      <div className="quality-issues">
                        <strong>Issues</strong>
                        <ul>
                          {item.issues.map((issue, index) => (
                            <li key={index}>{issue}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                ))
              ) : (
                <p className="empty-state">No evidence quality data available.</p>
              )}
            </div>

            <h3 className="quality-subtitle">Hypothesis Completeness</h3>

            <div className="assessment-explanation completeness-explanation">
              <strong>What does hypothesis completeness measure?</strong>
              <p>
                Completeness measures how much of the telemetry required
                to investigate each hypothesis is available. Missing
                telemetry reduces completeness. A high percentage does
                not prove the hypothesis or establish causation.
              </p>
            </div>

            <div className="completeness-grid">
              {result.evidence_quality?.hypothesis_completeness?.length ? (
                result.evidence_quality.hypothesis_completeness.map((item) => (
                  <div className="completeness-card" key={item.hypothesis_id}>
                    <div className="completeness-header">
                      <strong>{item.hypothesis_id}</strong>
                      <strong>
                        {Math.round(item.completeness_ratio * 100)}%
                      </strong>
                    </div>

                    <div className="completeness-track">
                      <div
                        className="completeness-fill"
                        style={{
                          width: `${item.completeness_ratio * 100}%`,
                        }}
                      />
                    </div>

                    <div className="completeness-details">
                      <div>
                        <h4>Available Telemetry</h4>
                        {item.available_telemetry.length > 0 ? (
                          <ul>
                            {item.available_telemetry.map((metric, index) => (
                              <li key={index}>{metric}</li>
                            ))}
                          </ul>
                        ) : (
                          <p>None available</p>
                        )}
                      </div>

                      <div>
                        <h4>Missing Telemetry</h4>
                        {item.missing_telemetry.length > 0 ? (
                          <ul>
                            {item.missing_telemetry.map((metric, index) => (
                              <li key={index}>{metric}</li>
                            ))}
                          </ul>
                        ) : (
                          <p>None missing</p>
                        )}
                      </div>
                    </div>
                  </div>
                ))
              ) : (
                <p className="empty-state">
                  No hypothesis completeness data available.
                </p>
              )}
            </div>

            {result.evidence_quality?.missing_information?.length > 0 && (
              <div className="missing-information">
                <h3>Missing Information</h3>
                <ul>
                  {result.evidence_quality.missing_information.map((item, index) => (
                    <li key={index}>{item}</li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          {/* ==================================================
              HYPOTHESES
          ================================================== */}

          <section>

            <div className="section-title">

              <Search size={22} />

              <h2>
                Competing Hypotheses
              </h2>

            </div>

            <div className="hypotheses">

              {result.hypotheses &&
                result.hypotheses.map(
                  (hypothesis) => (

                    <div
                      className="hypothesis-card"
                      key={
                        hypothesis.hypothesis_id
                      }
                    >

                      <div className="hypothesis-header">

                        <div>

                          <span className="hypothesis-id">
                            {
                              hypothesis.hypothesis_id
                            }
                          </span>

                          <h3>
                            {
                              hypothesis.title
                            }
                          </h3>

                        </div>

                        <div className="confidence">

                          {(
                            hypothesis.confidence * 100
                          ).toFixed(0)}

                          %

                        </div>

                      </div>

                      <p>
                        {
                          hypothesis.explanation
                        }
                      </p>

                      <div className="evidence-columns">

                        {/* Supporting */}

                        <div>

                          <h4>
                            Supporting Evidence
                          </h4>

                          <ul>

                            {hypothesis.supporting_evidence &&
                              hypothesis.supporting_evidence.map(
                                (
                                  item,
                                  index
                                ) => (

                                  <li
                                    key={index}
                                  >
                                    {item}
                                  </li>

                                )
                              )}

                          </ul>

                        </div>

                        {/* Contradicting */}

                        <div>

                          <h4>
                            Contradicting Evidence
                          </h4>

                          <ul>

                            {hypothesis.contradicting_evidence &&
                              hypothesis.contradicting_evidence.map(
                                (
                                  item,
                                  index
                                ) => (

                                  <li
                                    key={index}
                                  >
                                    {item}
                                  </li>

                                )
                              )}

                          </ul>

                        </div>

                        {/* Missing */}

                        <div>

                          <h4>
                            Missing Evidence
                          </h4>

                          <ul>

                            {hypothesis.missing_evidence &&
                              hypothesis.missing_evidence.map(
                                (
                                  item,
                                  index
                                ) => (

                                  <li
                                    key={index}
                                  >
                                    {item}
                                  </li>

                                )
                              )}

                          </ul>

                        </div>

                      </div>

                    </div>
                  )
                )}

            </div>

          </section>

          {/* ==================================================
              HYPOTHESIS CHALLENGES
          ================================================== */}

          <section className="challenges-section">

            <div className="section-title">

              <AlertTriangle size={22} />

              <h2>
                Hypothesis Challenges
              </h2>

            </div>

            <div className="challenges">

              {result.challenges &&
                result.challenges.map(
                  (challenge, index) => (

                    <div
                      className="challenge-card"
                      key={
                        challenge.hypothesis_id ||
                        index
                      }
                    >

                      <div className="challenge-header">

                        <span className="hypothesis-id">
                          {
                            challenge.hypothesis_id
                          }
                        </span>

                        <h3>
                          Challenge to{" "}
                          {
                            result.hypotheses.find(
                              (hypothesis) =>
                                hypothesis.hypothesis_id ===
                                challenge.hypothesis_id
                            )?.title ||
                              "Hypothesis"
                          }
                        </h3>

                      </div>

                      <div className="challenge-main">

                        <h4>Challenge</h4>

                        <p>
                          {challenge.challenge}
                        </p>

                      </div>

                      <div className="challenge-grid">

                        <div>

                          <h4>
                            Weaknesses
                          </h4>

                          <ul>

                            {challenge.weaknesses &&
                              challenge.weaknesses.map(
                                (
                                  weakness,
                                  index
                                ) => (

                                  <li
                                    key={index}
                                  >
                                    {weakness}
                                  </li>

                                )
                              )}

                          </ul>

                        </div>

                        <div>

                          <h4>
                            Alternative Explanations
                          </h4>

                          <ul>

                            {challenge.alternative_explanations &&
                              challenge.alternative_explanations.map(
                                (
                                  alternative,
                                  index
                                ) => (

                                  <li
                                    key={index}
                                  >
                                    {alternative}
                                  </li>

                                )
                              )}

                          </ul>

                        </div>

                        <div>

                          <h4>
                            Required Evidence
                          </h4>

                          <ul>

                            {challenge.required_evidence &&
                              challenge.required_evidence.map(
                                (
                                  evidence,
                                  index
                                ) => (

                                  <li
                                    key={index}
                                  >
                                    {evidence}
                                  </li>

                                )
                              )}

                          </ul>

                        </div>

                      </div>

                    </div>
                  )
                )}

            </div>

          </section>

          {/* ==================================================
              CAUSAL REASONING
          ================================================== */}

          <section className="causal-section">

            <div className="section-title">

              <Activity size={22} />

              <h2>
                Evidence and Causal Reasoning
              </h2>

            </div>

            {result.causal_graph && (

              <div className="causal-graph">

                <div className="causal-nodes">

                  {result.causal_graph.nodes &&
                    result.causal_graph.nodes.map(
                      (node) => (

                        <div
                          className={`causal-node ${node.node_type}`}
                          key={node.node_id}
                        >

                          <span className="causal-node-type">
                            {node.node_type}
                          </span>

                          <h3>
                            {node.label}
                          </h3>

                          <p>
                            {node.description}
                          </p>

                        </div>
                      )
                    )}

                </div>

                <div className="causal-relationships">

                  <h3>
                    Evidence and Causal Relationships
                  </h3>

                  <p className="causal-explanation">
                    Evidence-support relationships show which observations
                    support a hypothesis. Potential causal relationships
                    represent possible mechanisms, not confirmed causation.
                  </p>

                  {result.causal_graph.edges &&
                    result.causal_graph.edges.map(
                      (edge, index) => {

                        const sourceNode =
                          result.causal_graph.nodes.find(
                            (node) =>
                              node.node_id ===
                              edge.source
                          );

                        const targetNode =
                          result.causal_graph.nodes.find(
                            (node) =>
                              node.node_id ===
                              edge.target
                          );

                        const relationship = String(
                          edge.relationship || "unspecified"
                        ).toLowerCase();

                        const relationshipLabels = {
                          supports: "Evidence supports this hypothesis",
                          could_cause: "Potential causal relationship",
                          could_contribute_to:
                            "Potential contributing relationship",
                        };

                        const relationshipLabel =
                          relationshipLabels[relationship] ||
                          `Relationship: ${relationship.replaceAll("_", " ")}`;

                        const relationshipClass =
                          relationship.replace(/[^a-z0-9_-]/g, "-");

                        return (
                          <div
                            className={`causal-edge ${relationshipClass}`}
                            key={`${edge.source}-${edge.target}-${index}`}
                          >

                            <div className="causal-edge-path">

                              <strong>
                                {
                                  sourceNode?.label ||
                                  edge.source
                                }
                              </strong>

                              <span className="causal-arrow">
                                →
                              </span>

                              <strong>
                                {
                                  targetNode?.label ||
                                  edge.target
                                }
                              </strong>

                            </div>

                            <div
                              className={`causal-relationship ${relationshipClass}`}
                            >
                              {relationshipLabel}
                            </div>

                            <div className="causal-evidence">

                              <h4>
                                Evidence
                              </h4>

                              <ul>

                                {edge.evidence &&
                                  edge.evidence.map(
                                    (
                                      evidence,
                                      evidenceIndex
                                    ) => (

                                      <li
                                        key={
                                          evidenceIndex
                                        }
                                      >
                                        {evidence}
                                      </li>

                                    )
                                  )}

                              </ul>

                            </div>

                          </div>
                        );
                      }
                    )}

                </div>

              </div>
            )}

          </section>

          {/* ==================================================
              ROOT CAUSE ANALYSIS
          ================================================== */}

          {result.root_cause && (

            <section className="root-cause-section">

              <div className="section-title">

                <SearchCheck size={22} />

                <h2>
                  Root Cause Analysis
                </h2>

              </div>

              <div className="root-cause-card">

                {/* Primary hypothesis */}

                <div className="root-cause-header">

                  <div>

                    <span className="root-cause-label">
                      Primary Hypothesis
                    </span>

                    <h3>
                      {
                        result.root_cause
                          .primary_hypothesis
                      }
                    </h3>

                    <span className="hypothesis-id">
                      {
                        result.root_cause
                          .primary_hypothesis_id
                      }
                    </span>

                  </div>

                  <div className="root-cause-confidence">

                    <span>
                      Confidence
                    </span>

                    <strong>
                      {Math.round(
                        result.root_cause.confidence *
                          100
                      )}
                      %
                    </strong>

                  </div>

                </div>

                {/* Conclusion */}

                <div className="root-cause-conclusion">

                  <h4>
                    Conclusion
                  </h4>

                  <p>
                    {
                      result.root_cause
                        .conclusion
                    }
                  </p>

                </div>

                {/* Reasoning */}

                <div className="root-cause-block">

                  <h4>
                    Reasoning
                  </h4>

                  <ul>

                    {result.root_cause.reasoning?.map(
                      (reason, index) => (

                        <li key={index}>
                          {reason}
                        </li>

                      )
                    )}

                  </ul>

                </div>

                {/* Evidence */}

                <div className="root-cause-grid">

                  <div className="root-cause-subcard">

                    <h4>
                      Supporting Evidence
                    </h4>

                    {result.root_cause
                      .supporting_evidence
                      ?.length ? (

                      <ul>

                        {result.root_cause
                          .supporting_evidence
                          .map(
                            (
                              evidence,
                              index
                            ) => (

                              <li
                                key={index}
                              >
                                {evidence}
                              </li>

                            )
                          )}

                      </ul>

                    ) : (

                      <p className="empty-state">
                        No supporting evidence
                        recorded.
                      </p>

                    )}

                  </div>

                  <div className="root-cause-subcard">

                    <h4>
                      Contradicting Evidence
                    </h4>

                    {result.root_cause
                      .contradicting_evidence
                      ?.length ? (

                      <ul>

                        {result.root_cause
                          .contradicting_evidence
                          .map(
                            (
                              evidence,
                              index
                            ) => (

                              <li
                                key={index}
                              >
                                {evidence}
                              </li>

                            )
                          )}

                      </ul>

                    ) : (

                      <p className="empty-state">
                        No contradicting evidence
                        recorded.
                      </p>

                    )}

                  </div>

                </div>

                {/* Unresolved questions */}

                <div className="root-cause-block unresolved">

                  <h4>
                    Unresolved Questions
                  </h4>

                  {result.root_cause
                    .unresolved_questions
                    ?.length ? (

                    <ul>

                      {result.root_cause
                        .unresolved_questions
                        .map(
                          (
                            question,
                            index
                          ) => (

                            <li
                              key={index}
                            >
                              {question}
                            </li>

                          )
                        )}

                    </ul>

                  ) : (

                    <p className="empty-state">
                      No unresolved questions.
                    </p>

                  )}

                </div>

              </div>

            </section>
          )}

          {/* ==================================================
              RECOMMENDED NEXT STEPS
          ================================================== */}

          <section className="next-steps">

            <div className="section-title">

              <Activity size={22} />

              <h2>
                Recommended Next Steps
              </h2>

            </div>

            <ol>

              {result.recommended_next_steps &&
                result.recommended_next_steps.map(
                  (step, index) => (

                    <li key={index}>
                      {step}
                    </li>

                  )
                )}

            </ol>

          </section>

        </>
      )}

    </div>
  );
}

export default App;