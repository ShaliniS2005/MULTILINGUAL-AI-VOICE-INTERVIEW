
import { useEffect, useState } from "react";
import { checkBackend } from "./api";

function BackendTest() {
  const [status, setStatus] = useState("Checking backend...");

  useEffect(() => {
    checkBackend()
      .then((response) => {
        setStatus("Backend Connected Successfully!");
        console.log("Backend Response:", response.data);
      })
      .catch((error) => {
        setStatus("Backend Connection Failed!");
        console.error("Connection Error:", error);
      });
  }, []);

  return (
    <div style={{
      padding: "15px",
      margin: "20px",
      borderRadius: "10px",
      background: "#e8f5e9",
      color: "#166534"
    }}>
      <h3>{status}</h3>
    </div>
  );
}

export default BackendTest;
