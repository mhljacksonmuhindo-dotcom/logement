import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api, { errorMessage } from "../api";
import { useAuth } from "../AuthContext";

export default function Auth() {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ name: "", phone: "", password: "", role: "student" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const body = mode === "login" ? { phone: form.phone, password: form.password } : form;
      const { data } = await api.post(mode === "login" ? "/auth/login" : "/auth/register", body);
      login(data.token, data.user);
      navigate("/");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="panel narrow" onSubmit={submit}>
      <h1>{mode === "login" ? "Connexion" : "Créer un compte"}</h1>
      {mode === "register" && (
        <>
          <label>Nom complet<input required value={form.name} onChange={set("name")} /></label>
          <label>Je suis
            <select value={form.role} onChange={set("role")}>
              <option value="student">Étudiant (je cherche un kot)</option>
              <option value="landlord">Bailleur (je propose un kot)</option>
            </select>
          </label>
        </>
      )}
      <label>Téléphone<input required inputMode="tel" placeholder="0812345678" value={form.phone} onChange={set("phone")} /></label>
      <label>Mot de passe<input required type="password" minLength={6} value={form.password} onChange={set("password")} /></label>
      {error && <p className="error">{error}</p>}
      <button className="btn" disabled={busy}>{mode === "login" ? "Se connecter" : "Créer mon compte"}</button>
      <button type="button" className="link" onClick={() => setMode(mode === "login" ? "register" : "login")}>
        {mode === "login" ? "Pas de compte ? Inscris-toi" : "Déjà un compte ? Connecte-toi"}
      </button>
    </form>
  );
}
