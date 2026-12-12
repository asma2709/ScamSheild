import { useEffect, useState } from "react";
import { getHealth } from "../services/api.js";

/** Returns "checking" | "online" | "offline" for the FastAPI /health endpoint. */
export default function useBackendHealth() {
  const [status, setStatus] = useState("checking");
  useEffect(() => {
    let active = true;
    getHealth()
      .then((data) => active && setStatus(data?.status === "ok" ? "online" : "offline"))
      .catch(() => active && setStatus("offline"));
    return () => { active = false; };
  }, []);
  return status;
}
