import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api";
import ListingCard from "../components/ListingCard";

export default function Admin() {
  const [pending, setPending] = useState(null);
  const [reports, setReports] = useState([]);

  const load = () => {
    api.get("/admin/pending").then((r) => setPending(r.data));
    api.get("/admin/reports").then((r) => setReports(r.data));
  };
  useEffect(load, []);

  const moderate = async (l, action) => {
    await api.post(`/admin/listings/${l.id}/${action}`);
    load();
  };
  const verify = async (l) => {
    await api.post(`/admin/users/${l.landlord.id}/verify`);
    alert(`${l.landlord.name} est maintenant bailleur vérifié.`);
  };

  if (!pending) return <p className="muted">Chargement…</p>;
  return (
    <>
      <h1>À valider ({pending.length})</h1>
      {pending.length === 0 && <p>Aucune annonce en attente.</p>}
      <div className="grid">
        {pending.map((l) => (
          <ListingCard key={l.id} l={l}>
            <div className="row actions">
              <button className="btn small" onClick={() => moderate(l, "approve")}>Valider</button>
              <button className="btn small ghost" onClick={() => moderate(l, "reject")}>Rejeter</button>
              <button className="link" onClick={() => verify(l)}>Vérifier le bailleur</button>
            </div>
          </ListingCard>
        ))}
      </div>

      <h2>Signalements ({reports.length})</h2>
      {reports.length === 0 && <p>Aucun signalement.</p>}
      <ul className="reports">
        {reports.map((r) => (
          <li key={r.id}>
            <Link to={`/annonce/${r.listing.id}`}>{r.listing.title}</Link> — {r.reason}
            <span className="muted"> ({new Date(r.created_at).toLocaleDateString("fr-FR")})</span>
            {r.listing.status !== "rejected" && (
              <button className="link" onClick={() => moderate(r.listing, "reject")}>Retirer l'annonce</button>
            )}
          </li>
        ))}
      </ul>
    </>
  );
}
