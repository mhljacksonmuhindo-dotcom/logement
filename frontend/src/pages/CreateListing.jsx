import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api, { errorMessage } from "../api";
import { MapPicker } from "../components/MapView";

export default function CreateListing() {
  const [f, setF] = useState({
    title: "", price: "", currency: "USD", kind: "chambre", commune: "",
    landmark: "", description: "", has_water: false, has_electricity: false,
  });
  const [pos, setPos] = useState(null);
  const [files, setFiles] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  const set = (k) => (e) =>
    setF({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    const fd = new FormData();
    Object.entries(f).forEach(([k, v]) => fd.append(k, v));
    if (pos) { fd.append("latitude", pos[0]); fd.append("longitude", pos[1]); }
    files.forEach((file) => fd.append("photos", file));
    try {
      await api.post("/listings", fd);
      navigate("/mes-annonces");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="panel" onSubmit={submit}>
      <h1>Publier un kot</h1>
      <label>Titre
        <input required value={f.title} onChange={set("title")} placeholder="Chambre simple près de l'UNILUK" /></label>
      <div className="row">
        <label>Prix par mois
          <input required type="number" min="1" value={f.price} onChange={set("price")} />
          </label>
        <label>Devise
          <select value={f.currency} onChange={set("currency")}>
            <option>USD</option>
          <option>CDF</option>
          </select>
        </label>
        <label>Type
          <select value={f.kind} onChange={set("kind")}>
            <option value="chambre">Chambre</option>
            <option value="studio">Studio</option>
            <option value="appartement">Appartement</option>
          </select>
        </label>
      </div>
      <div className="row">
        <label>Commune ou quartier
          <input required value={f.commune} onChange={set("commune")} placeholder="mususa" />
          </label>
        <label>Repère
          <input value={f.landmark} onChange={set("landmark")} placeholder="Derrière vuhima" />
          </label>
      </div>
      <label>Description<textarea rows="4" value={f.description} onChange={set("description")} /></label>
      <div className="row">
        <label className="check">
          <input type="checkbox" checked={f.has_water} onChange={set("has_water")} /> Eau</label>
        <label className="check">
          <input type="checkbox" checked={f.has_electricity} onChange={set("has_electricity")} />
           Électricité</label>
      </div>
      <label>Photos (6 maximum)
        <input type="file" accept="image/*" multiple onChange={(e) => setFiles([...e.target.files].slice(0, 6))} />
      </label>
      <p className="muted">Clique sur la carte pour placer ton logement{pos && ` (${pos[0].toFixed(4)}, ${pos[1].toFixed(4)})`}.</p>
      <MapPicker value={pos} onChange={setPos} />
      {error && <p className="error">{error}</p>}
      <button className="btn" disabled={busy}>{busy ? "Envoi…" : "Envoyer pour validation"}</button>
    </form>
  );
}
