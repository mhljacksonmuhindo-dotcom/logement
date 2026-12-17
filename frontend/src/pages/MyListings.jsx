import { useEffect, useState } from "react";
import api, { errorMessage } from "../api";
import ListingCard from "../components/ListingCard";

export default function MyListings() {
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api.get("/listings/mine").then((r) => setItems(r.data)); }, []);

  const setStatus = async (l, status) => {
    try {
      const { data } = await api.patch(`/listings/${l.id}/status`, { status });
      setItems(items.map((i) => (i.id === l.id ? data : i)));
    } catch (e) { setError(errorMessage(e)); }
  };
  const remove = async (l) => {
    if (!window.confirm("Supprimer cette annonce ?")) return;
    await api.delete(`/listings/${l.id}`);
    setItems(items.filter((i) => i.id !== l.id));
  };

  if (!items) return <p className="muted">Chargement…</p>;
  return (
    <>
      <h1>Mes annonces</h1>
      {error && <p className="error">{error}</p>}
      {items.length === 0 && <p>Tu n'as publié aucune annonce.</p>}
      <div className="grid">
        {items.map((l) => (
          <ListingCard key={l.id} l={l}>
            <div className="row actions">
              {l.status === "approved" && <button className="btn small" onClick={() => setStatus(l, "rented")}>Marquer loué</button>}
              {l.status === "rented" && <button className="btn small" onClick={() => setStatus(l, "approved")}>Remettre en ligne</button>}
              <button className="link" onClick={() => remove(l)}>Supprimer</button>
            </div>
          </ListingCard>
        ))}
      </div>
    </>
  );
}
