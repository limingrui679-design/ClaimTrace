import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import Home from "../app/page";
import "../app/globals.css";
import { READ_ONLY_DEMO } from "../app/workspace-config";
import { FederalStudy } from "../app/federal";

function Studio() {
  const [route, setRoute] = useState(window.location.hash);
  useEffect(() => {
    const go = () => setRoute(window.location.hash);
    window.addEventListener("hashchange", go);
    return () => window.removeEventListener("hashchange", go);
  }, []);
  const inWorkspace = route === "#workspace" || route === "#treasury";
  useEffect(() => {
    if (!READ_ONLY_DEMO) return;
    if (inWorkspace || !route || route === "#inventory") {
      window.scrollTo(0, 0);
      return;
    }
    document.getElementById(route.slice(1))?.scrollIntoView();
  }, [route, inWorkspace]);
  if (!READ_ONLY_DEMO) return <Home />;
  return (
    <>
      <div hidden={inWorkspace}>
        <FederalStudy />
      </div>
      <div hidden={!inWorkspace}>
        <Home treasury={route === "#treasury"} />
      </div>
    </>
  );
}

const root = document.getElementById("root");

if (!root) {
  throw new Error("ClaimTrace root element was not found");
}

createRoot(root).render(
  <StrictMode>
    <Studio />
  </StrictMode>,
);
