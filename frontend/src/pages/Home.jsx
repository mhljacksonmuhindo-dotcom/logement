import { useEffect, useState } from "react";
import api, { errorMessage } from "../api";
import { useAuth } from "../AuthContext";
import ListingCard from "../components/ListingCard";
import { useNavigate } from "react-router-dom";

const initial = {
  commune: "", kind: "", max_price_usd: "", water: false, electricity: false,
  university_id: "", max_distance_km: "", sort: "recent",
};

export default function Home() {
  const [filters, setFilters] = useState(initial);
  const [items, setItems] = useState([]);
  const [communes, setCommunes] = useState([]);
  const [universities, setUniversities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const { user } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    api.get("/communes").then((r) => setCommunes(r.data)).catch(() => {});
    api.get("/universities").then((r) => setUniversities(r.data)).catch(() => {});
  }, []);

  useEffect(() => {
    const params = {};
    Object.entries(filters).forEach(([k, v]) => {
      if (v !== "" && v !== false) params[k] = v;
    });
    setLoading(true);
    api.get("/listings", { params })
      .then((r) => { setItems(r.data); setError(""); })
      .catch((e) => setError(errorMessage(e)))
      .finally(() => setLoading(false));
  }, [filters]);

  const set = (k) => (e) =>
    setFilters({ ...filters, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  const toggleFav = async (l) => {
    if (!user) return navigate("/connexion");
    const { data } = await api.post(`/listings/${l.id}/favorite`);
    setItems(items.map((i) => (i.id === l.id ? { ...i, is_favorite: data.is_favorite } : i)));
  };

  return (
    <>
      <section className="hero">
        <h1>Trouve ton kot près du campus</h1>
        <p>Des chambres et studios(secretariat) à lukanga ou allieurs, avec le prix, le quartier et la distance à ton université.</p>
      </section>

      <section className="filters">
        <label>Université
          <select value={filters.university_id} onChange={set("university_id")}>
            <option value="">—</option>
            {universities.map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}
          </select>
        </label>
        <label>Distance max (km)
          <input type="number" min="0" step="0.5" disabled={!filters.university_id}
                 value={filters.max_distance_km} onChange={set("max_distance_km")} />
        </label>
        <label>Commune ou quartier
          <select value={filters.commune} onChange={set("commune")}>
            <option value="">Toutes</option>
            {communes.map((c) => <option key={c}>{c}</option>)}
          </select>
        </label>
        <label>Type
          <select value={filters.kind} onChange={set("kind")}>
            <option value="">Tous</option>
            <option value="chambre">Chambre</option>
            <option value="studio">Studio</option>
            <option value="appartement">Appartement</option>
          </select>
        </label>
        <label>Budget max ($)
          <input type="number" min="0" value={filters.max_price_usd} onChange={set("max_price_usd")} />
        </label>
        <label>Trier par
          <select value={filters.sort} onChange={set("sort")}>
            <option value="recent">Plus récentes</option>
            <option value="price">Prix croissant</option>
            <option value="distance" disabled={!filters.university_id}>Distance</option>
          </select>
        </label>
        <label className="check"><input type="checkbox" checked={filters.water} onChange={set("water")} /> Eau</label>
        <label className="check"><input type="checkbox" checked={filters.electricity} onChange={set("electricity")} /> Électricité</label>
        <button className="link" onClick={() => setFilters(initial)}>Réinitialiser</button>
      </section>

      {error && <p className="error">{error}</p>}
      {loading ? <p className="muted">Chargement…</p> : (
        <>
          <p className="muted">{items.length} annonce{items.length > 1 ? "s" : ""}</p>
          {items.length === 0 && <p>Aucun logement ne correspond. Élargis la distance ou le budget.</p>}
          <div className="grid">
            {items.map((l) => <ListingCard key={l.id} l={l} onFavorite={toggleFav} />)}
          </div>
        </>
      )}
    </>
  );
}
