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

function App() {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const investigateIncident = async () => {
    setLoading(true);
    setError(null);
    setResult(null);

    const payload = {
      incident_id: "INC-001",
      service: "payment-api",
      severity: "HIGH",
      started_at: "2026-09-22T10:30:00",

      symptoms: [
        "API latency increased",
        "HTTP 500 errors increased",
        "Database connections increased",
      ],

      affected_services: [
        "payment-api",
        "orders-api",
        "postgres-db",
      ],

      description:
        "Payment API experiencing elevated latency and errors.",
    };

    try {
      const response = await axios.post(
        "http://127.0.0.1:8000/api/v1/investigate",
        payload
      );

      setResult(response.data);
    } catch (err) {
      console.error("Investigation error:", err);

      if (err.response) {
        setError(
          `API error: ${err.response.status} ${err.response.statusText}`
        );
      } else if (err.request) {
        setError(
          "Could not connect to the CloudScientist API. Make sure FastAPI is running."
        );
      } else {
        setError("An unexpected error occurred.");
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
          System Online
        </div>
      </header>

      {/* ==================================================
          INCIDENT
      ================================================== */}

      <section className="incident-card">

        <div className="section-title">
          <AlertTriangle size={22} />
          <h2>Active Incident</h2>
        </div>

        <div className="incident-grid">

          <div>
            <span>Incident ID</span>
            <strong>INC-001</strong>
          </div>

          <div>
            <span>Service</span>
            <strong>payment-api</strong>
          </div>

          <div>
            <span>Severity</span>
            <strong className="severity-high">
              HIGH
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

        {/* ==================================================
            SYMPTOMS
        ================================================== */}

        <div className="symptoms">

          <h3>Observed Symptoms</h3>

          <ul>
            <li>API latency increased</li>
            <li>HTTP 500 errors increased</li>
            <li>Database connections increased</li>
          </ul>

        </div>

        {/* ==================================================
            INVESTIGATE BUTTON
        ================================================== */}

        <button
          className="investigate-button"
          onClick={investigateIncident}
          disabled={loading}
        >
          <Search size={18} />

          {loading
            ? "Investigating..."
            : "Investigate Incident"}
        </button>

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

                      <strong>
                        Value: {String(item.value)}
                      </strong>

                    </div>
                  )
                )}

            </div>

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
                Causal Reasoning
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
                    Causal Relationships
                  </h3>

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

                        return (
                          <div
                            className="causal-edge"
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

                            <div className="causal-relationship">
                              {edge.relationship}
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