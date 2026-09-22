import { useState } from "react";
import axios from "axios";
import {
  AlertTriangle,
  CheckCircle,
  Search,
  Server,
  Activity,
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

    // --------------------------------------------------
    // Incident sent to the backend
    // Evidence is now collected by EvidenceAgent
    // --------------------------------------------------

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

            <strong>
              INC-001
            </strong>

          </div>


          <div>

            <span>Service</span>

            <strong>
              payment-api
            </strong>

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

          <h3>
            Observed Symptoms
          </h3>

          <ul>

            <li>
              API latency increased
            </li>

            <li>
              HTTP 500 errors increased
            </li>

            <li>
              Database connections increased
            </li>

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

          <span>
            {error}
          </span>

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


            <p>
              {result.summary}
            </p>

          </section>


          {/* ==================================================
              EVIDENCE
          ================================================== */}

          <section>

            <div className="section-title">

              <Activity size={22} />

              <h2>
                Evidence
              </h2>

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
                        Value:{" "}
                        {String(item.value)}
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

                      {/* Header */}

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
                            hypothesis.confidence *
                            100
                          ).toFixed(0)}

                          %

                        </div>

                      </div>


                      {/* Explanation */}

                      <p>
                        {
                          hypothesis.explanation
                        }
                      </p>


                      {/* Evidence columns */}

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
                                    key={
                                      index
                                    }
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
                                    key={
                                      index
                                    }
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
                                    key={
                                      index
                                    }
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

                    <li
                      key={index}
                    >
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