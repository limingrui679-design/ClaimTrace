import { ValidationStudy } from "./validation-study";
import { useState } from "react";
import plans from "./capacity.json";
import trials from "./priorities.json";
import "./federal.css";

const repo = "https://github.com/limingrui679-design/ClaimTrace";
const decimals = (x: number) => x.toFixed(5);
function Options({
  title,
  choices,
  value,
  onChange,
  suffix = "",
}: {
  title: string;
  choices: number[];
  value: number;
  onChange: (n: number) => void;
  suffix?: string;
}) {
  return (
    <div className="ct-options" role="group" aria-label={title}>
      <span>{title}</span>
      <div>
        {choices.map((n) => (
          <button key={n} aria-pressed={n === value} onClick={() => onChange(n)}>
            {n === 0 ? "None" : n + suffix}
          </button>
        ))}
      </div>
    </div>
  );
}

export function FederalStudy() {
  const [budget, setBudget] = useState(50);
  const [share, setShare] = useState(50);
  const [limit, setLimit] = useState(5);
  const [selected, choose] = useState("");
  const [review, setReview] = useState(100);
  const [checks, setChecks] = useState(50);
  const [policy, policyChange] = useState(50);
  const sample = plans.find(
    (x) => x.budget === budget && x.share === share && x.cap === (limit || budget),
  )!;
  const free = budget - sample.used;
  const alternatives = plans
    .filter((p) => p.share === share && p.budget === budget)
    .sort((a, b) => a.cap - b.cap);
  const next = alternatives.find((p) => p.cap > sample.cap);
  const labelCap = (n: number) => (n === budget ? "No cap" : String(n));
  const gain = next ? sample.after - next.after : 0;
  const org = sample.groups.find((g) => g.name === selected) ?? sample.groups[0];
  const scale = Math.max(...sample.groups.map((x) => x.count));
  const points = trials.filter((x) => x.total === review && x.share === policy);
  const scope = points.find((x) => x.n === checks)!;
  const saved = sample.before - sample.after;
  return (
    <div className="ct-study">
      <a className="ct-skip" href="#allocation">
        Skip to the capacity test
      </a>
      <header className="ct-banner">
        <nav className="ct-wrap" aria-label="Study navigation">
          <a className="ct-brand" href="#inventory">
            <span className="brand-mark" aria-hidden="true">
              <i />
              <i />
              <i />
            </span>
            ClaimTrace
          </a>
          <div>
            <button type="button" className="study-trigger" data-study-open="head" popoverTarget="study-pending" popoverTargetAction="show" aria-haspopup="dialog" aria-label="Open study · What should a review queue optimize?"><svg viewBox="0 0 22 18" aria-hidden="true" width="19" height="18"><path d="M2 4h17M4 9h11M8 14h12" stroke="currentColor" strokeWidth="1.6"/><path d="M12 1v6M7 6v6M17 11v6" stroke="currentColor" strokeWidth="3"/></svg>Study</button>
            <a href="#allocation">Agency limits</a>
            <a href="#priority">Verification order</a>
            <a href="#sources">Data</a>
            <a
              data-repo="code"
              href="https://github.com/limingrui679-design/ClaimTrace/tree/main/app"
              target="_blank"
              rel="noopener noreferrer"
            >
              GitHub
            </a>
          </div>
          <a className="ct-launch" href="#workspace">
            Audit workspace
          </a>
        </nav>
      </header>
      <div id="follow-up" />
      <main id="inventory">
        <div className="ct-intro ct-wrap">
          <div>
            <p className="ct-label">Federal AI inventory &nbsp; / &nbsp; 2025</p>
            <h1>
              Which AI cases should reviewers <em>check first?</em>
            </h1>
            <p>
              Two oversight policies pick different cases for review. When high-impact status is
              unknown, a targeted check can narrow the gap between their best and worst possible
              outcomes.
            </p>
          </div>
          <figure className="ct-pop">
            <figcaption>
              <strong>3,586</strong> eligible use cases across 41 agencies
            </figcaption>
            <div aria-hidden="true">
              {[444, 2716, 426].map((n) => (
                <i key={n} style={{ flex: n }} />
              ))}
            </div>
            <ul>
              <li>
                High impact <b>444</b>
              </li>
              <li>
                Other declared <b>2,716</b>
              </li>
              <li>
                Unresolved <b>426</b>
              </li>
            </ul>
          </figure>
        </div>
        <section id="allocation" className="ct-wrap ct-block">
          <div className="ct-title">
            <div>
              <p className="ct-label">Capacity test</p>
              <h2>How many checks can agencies take?</h2>
            </div>
            <button
              className="ct-reset"
              onClick={() => {
                setBudget(50);
                setShare(50);
                setLimit(5);
                choose("");
              }}
            >
              Reset limits
            </button>
          </div>
          <div className="ct-top">
            <div className="ct-side">
              <Options
                title="Verification budget"
                choices={[25, 50, 100]}
                value={budget}
                onChange={setBudget}
              />
              <Options
                title="Checks per agency"
                choices={[2, 5, 10, 0]}
                value={limit}
                onChange={setLimit}
              />
              <Options
                title="Exploration share"
                choices={[25, 50, 75]}
                value={share}
                onChange={setShare}
                suffix="%"
              />
              <p>
                Of 100 oversight slots, the hybrid policy reserves {share} for stratified random
                selection. The comparison policy fills all 100 by score. The separate verification
                budget applies only to unresolved declarations.
              </p>
            </div>
            <div className="ct-layout">
              <div className="ct-status" aria-live="polite">
                <div>
                  <small>Assigned checks</small>
                  <b data-value="used">
                    {sample.used} <span>/ {budget}</span>
                  </b>
                </div>
                <div>
                  <small>Unfilled</small>
                  <b data-value="free">{free}</b>
                </div>
                <div>
                  <small>Agencies</small>
                  <b data-value="agencies">{sample.agencies}</b>
                </div>
              </div>
              <div className="ct-slots" aria-hidden="true">
                {Array.from({ length: budget }, (_, i) => (
                  <i className={i < sample.used ? "used" : ""} key={i} />
                ))}
              </div>
              <p className="ct-message">
                {free > 0 ? (
                  <>
                    A cap of {limit} leaves <strong>{free} checks unassigned</strong>. Increasing
                    the budget alone cannot fill them.
                  </>
                ) : (
                  <>
                    The plan assigns <strong>all {budget} checks</strong> across {sample.agencies}{" "}
                    {sample.agencies === 1 ? "agency" : "agencies"}.
                  </>
                )}
              </p>
              <div className="ct-width">
                <h3>Uncertainty left in the policy comparison</h3>
                {[
                  ["Before checks", sample.before],
                  ["Selected plan", sample.after],
                  ["No agency limit", sample.free],
                ].map(([name, v]) => (
                  <div key={String(name)}>
                    <span>{name}</span>
                    <i>
                      <i style={{ width: (Number(v) / sample.before) * 100 + "%" }} />
                    </i>
                    <b>{decimals(Number(v))}</b>
                  </div>
                ))}
                <p>
                  Range width in expected high-impact cases. The selected plan narrows the range by{" "}
                  <strong>{decimals(saved)}</strong> cases
                  {sample.after > sample.free
                    ? " and leaves a wider range than the unrestricted plan."
                    : " and matches the unrestricted plan."}
                </p>
              </div>
            </div>
          </div>
          <section className="ct-frontier" aria-labelledby="limit-h">
            <div>
              <p className="ct-label">Compare ceilings</p>
              <h3 id="limit-h">What would a looser cap buy?</h3>
              <p>
                Keep the same {budget} verification slots and {share}% exploration share. Read
                across each row to see how many agencies receive work and how much uncertainty
                remains.
              </p>
              <p className="ct-observation" aria-live="polite">
                {next ? (
                  <>
                    Changing the cap to{" "}
                    <strong>{next.cap === budget ? "unlimited" : next.cap}</strong> would fill{" "}
                    <strong>{next.used - sample.used}</strong> more slots and narrow the range by{" "}
                    <strong>{decimals(gain)}</strong> expected cases.
                  </>
                ) : (
                  <>
                    Without a cap, <strong>{sample.agencies}</strong> agencies receive all{" "}
                    {sample.used} checks. Try a lower cap to see how the queue spreads across
                    agencies.
                  </>
                )}
              </p>
            </div>
            <div className="ct-fit">
              <table>
                <caption>Remaining range in expected high-impact cases</caption>
                <thead>
                  <tr>
                    <th scope="col">Cap</th>
                    <th scope="col">Filled</th>
                    <th scope="col">Agencies</th>
                    <th scope="col">Width</th>
                  </tr>
                </thead>
                <tbody>
                  {alternatives.map((r) => (
                    <tr
                      key={r.cap}
                      data-ceiling={r.cap}
                      className={r.cap === sample.cap ? "ct-now" : ""}
                    >
                      <th scope="row">
                        <button
                          aria-pressed={r.cap === sample.cap}
                          onClick={() => setLimit(r.cap === budget ? 0 : r.cap)}
                        >
                          {labelCap(r.cap)}
                        </button>
                      </th>
                      <td>{r.used}</td>
                      <td>{r.agencies}</td>
                      <td>{decimals(r.after)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p>
                Select a cap to update the agency list below. Widths use the five-decimal scenario
                estimates.
              </p>
            </div>
          </section>
          <div className="ct-breakdown">
            <div>
              <h3>Inspect the allocation</h3>
              <p>Select an agency to see its contribution to the change in uncertainty.</p>
              <div className="ct-organizations" role="group" aria-label="Agencies receiving checks">
                {sample.groups.map((g) => (
                  <button
                    key={g.name}
                    aria-pressed={org.name === g.name}
                    onClick={() => choose(g.name)}
                  >
                    <b>{g.name}</b>
                    <span>
                      <i style={{ width: (100 * g.count) / scale + "%" }} />
                    </span>
                    <strong>{g.count}</strong>
                  </button>
                ))}
              </div>
            </div>
            <div className="ct-explain" aria-live="polite">
              <p className="ct-label">Agency detail</p>
              <h3>
                {org.name} · {org.count} {org.count === 1 ? "check" : "checks"}
              </h3>
              <p>
                Resolving these declarations removes <b>{decimals(org.gain)}</b> expected cases of
                uncertainty, or <b>{((100 * org.gain) / saved).toFixed(1)}%</b> of the total
                reduction.
              </p>
              <p>
                The first record in the full queue is <b>{sample.first}</b> ({sample.agency}). These
                allocations model agency limits using the public inventory.
              </p>
              <a href="/studies/orders.csv" download>
                Download the ordered checks
              </a>
            </div>
          </div>
        </section>
        <ValidationStudy />
        <section className="ct-wrap ct-block" id="priority">
          <div className="ct-title">
            <div>
              <p className="ct-label">Verification order</p>
              <h2>Does it matter which records come first?</h2>
            </div>
          </div>
          <p>
            Remove the agency limits to isolate the effect of order. Prioritizing the largest
            differences in selection probability resolves the most uncertainty per check. The
            alternative chooses unresolved records uniformly at random.
          </p>
          <div className="ct-pair">
            <Options
              title="Oversight slots"
              choices={[50, 100, 200]}
              value={review}
              onChange={setReview}
            />
            <Options
              title="Hybrid exploration share"
              choices={[25, 50, 75]}
              value={policy}
              onChange={policyChange}
              suffix="%"
            />
          </div>
          <div className="ct-ribbon">
            <b>Remaining range width</b>
            <span>Remaining range width · expected high-impact cases</span>
          </div>
          <div className="ct-headings">
            <span>Checks</span>
            <span>Targeted</span>
            <span>Uniform mean</span>
          </div>
          <div className="ct-series" role="group" aria-label="Checks completed">
            {points.map((r) => (
              <button
                key={r.n}
                data-n={r.n}
                aria-pressed={r.n === checks}
                onClick={() => setChecks(r.n)}
              >
                <b>{r.n}</b>
                {[r.target, r.uniform].map((v, i) => (
                  <span key={i}>
                    <i>
                      <i style={{ width: (100 * v) / points[0].target + "%" }} />
                    </i>
                    {v.toFixed(3)}
                  </span>
                ))}
              </button>
            ))}
          </div>
          <p className="ct-verdict" aria-live="polite">
            {checks === 426 ? (
              "Resolving every unknown removes all uncertainty from missing declarations."
            ) : checks === 0 ? (
              "Before the first check, the two verification orders have the same starting width."
            ) : (
              <>
                After <b>{checks}</b> {checks === 1 ? "check" : "checks"}, the range is{" "}
                <b>{(scope.uniform - scope.target).toFixed(3)} cases narrower</b> with targeted
                verification than the uniform mean.
              </>
            )}
          </p>
        </section>
        <section className="ct-wrap ct-bottom" id="sources">
          <div>
            <p className="ct-label">Data and method</p>
            <h2>Follow the evidence</h2>
            <p>
              The U.S. federal AI inventory includes 3,611 records for 2025. The analysis retains
              3,586 eligible cases. Each unresolved declaration contributes the absolute difference
              between two selection probabilities. The width measures uncertainty about expected
              review yield, independent of how an agency ultimately classifies the case.
            </p>
            <div className="ct-links">
              <a
                data-repo="guide"
                href="https://github.com/limingrui679-design/ClaimTrace/tree/main/product"
                target="_blank"
                rel="noopener noreferrer"
              >
                Architecture and checks
              </a>
              <a data-repo="manifest" href="/studies/release.json" download>
                Release checksums
              </a>
              <a href="/studies/capacity.csv" download>
                36 capacity scenarios
              </a>
              <a href="/studies/verification-priority.csv" download>
                72 ordering scenarios
              </a>
              <a href="/research/federal-oversight/sources.json">Source ledger</a>
              <a
                href={
                  repo + "/tree/032e5f542da5428c889f5372aea288537dc0f2d8/tools/federal_inventory"
                }
              >
                Reproduce the study
              </a>
            </div>
          </div>
          <div>
            <p className="ct-label">Audit workspace</p>
            <h2>Try a data revision</h2>
            <p>
              Compare two snapshots, inspect claims that change and export an audit report. Choose
              from six public datasets and four synthetic examples.
            </p>
            <div className="ct-links">
              <a href="#workspace">Browse ten cases</a>
              <a href="#treasury">Inspect Treasury yields</a>
            </div>
          </div>
        </section>
      </main>
      <footer className="ct-wrap">
        <span>ClaimTrace · Federal inventory study</span>
        <a href={repo}>GitHub repository</a>
      </footer>
    </div>
  );
}
