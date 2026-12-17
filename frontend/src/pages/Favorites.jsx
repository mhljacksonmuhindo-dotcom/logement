import { useEffect, useState } from "react";
import api from "../api";
import ListingCard from "../components/ListingCard";

export default function Favorites() {
  const [items, setItems] = useState(null);
  useEffect(() => { api.get("/listings/favorites").then((r) => setItems(r.data)); }, []);

  const toggle = async (l) => {
    await api.post(`/listings/${l.id}/favorite`);
    setItems(items.filter((i) => i.id !== l.id));
  };

  if (!items) return <p className="muted">Chargement…</p>;
  return (
    <>
      <h1>Mes favoris</h1>
      {items.length === 0 && <p>Tu n'as pas encore de favori. Touche ♡ sur une annonce pour la garder ici.</p>}
      <div className="grid">{items.map((l) => <ListingCard key={l.id} l={l} onFavorite={toggle} />)}</div>
    </>
  );
}
