"use client";
import { useEffect } from "react";
export function ValidationStudy() {
  useEffect(() => {
    if (document.getElementById("validation-module")) return;
    const script = document.createElement("script");
    script.id = "validation-module";
    script.type = "module";
    script.src = "/study.js";
    document.head.appendChild(script);
  }, []);
  return (
    <>
      {" "}
      <link rel="stylesheet" href="/study.css" />{" "}
      <div id="study-pending" popover="auto">
        <span role="status">Opening study…</span>
        <a href="?study=uncertainty">Reload study</a>
      </div>
      <section className="study-shelf" aria-labelledby="study-entry">
        <img
          loading="lazy"
          width="1200"
          height="630"
          src="/og.png"
          alt="Mean discoveries under agency masking. With 50 checks, the influence rule leaves the narrowest interval in the agency stress test. The original score uncovers more high-impact declarations. The two goals lead to different queues."
        />
        <div>
          <span className="study-kicker">Federal AI inventory · Masked declarations</span>
          <h2 id="study-entry">What should a review queue optimize?</h2>
          <p>
            With 50 checks, the influence rule leaves the narrowest interval in the agency stress
            test. The original score uncovers more high-impact declarations. The two goals lead to
            different queues.
          </p>
          <button
            type="button"
            data-study-open="entry"
            popoverTarget="study-pending"
            popoverTargetAction="show"
            aria-haspopup="dialog"
          >
            Explore the evidence
          </button>
        </div>
      </section>{" "}
    </>
  );
}
