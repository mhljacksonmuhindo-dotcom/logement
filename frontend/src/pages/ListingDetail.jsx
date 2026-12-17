import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import api, { errorMessage, photoUrl, money, whatsappLink } from "../api";
import { useAuth } from "../AuthContext";
import { MapView } from "../components/MapView";

export default function ListingDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [l, setL] = useState(null);
  const [unis, setUnis] = useState([]);
  const [uniId, setUniId] = useState("");
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    api.get("/universities").then((r) => setUnis(r.data)).catch(() => {});
  }, []);

  useEffect(() => {
    api.get(`/listings/${id}`, { params: uniId ? { university_id: uniId } : {} })
      .then((r) => setL(r.data))
      .catch((e) => setError(errorMessage(e)));
  }, [id, uniId]);

  if (error) return <p className="error">{error}</p>;
  if (!l) return <p className="muted">Chargement…</p>;

  const uni = unis.find((u) => String(u.id) === String(uniId));
  const needLogin = () => { navigate("/connexion"); };

  const favorite = async () => {
    if (!user) return needLogin();
    const { data } = await api.post(`/listings/${l.id}/favorite`);
    setL({ ...l, is_favorite: data.is_favorite });
  };

  const report = async () => {
    if (!user) return needLogin();
    const reason = window.prompt("Pourquoi signales-tu cette annonce ?");
    if (!reason) return;
    try {
      await api.post(`/listings/${l.id}/report`, { reason });
      setMsg("Merci, ton signalement a été envoyé.");
    } catch (e) { setMsg(errorMessage(e)); }
  };

  return (
    <article className="detail">
      <div className="gallery">
        {l.photos.length ? l.photos.map((p) => <img key={p} src={photoUrl(p)} alt={l.title} />)
                         : <div className="nophoto">Pas de photo</div>}
      </div>
      <div className="detail-main">
        <div>
          <h1>{l.title}</h1>
          <p className="price big">{money(l)}<small> /mois</small>
            <span className="muted"> ≈ {l.currency === "USD" ? `${l.price_cdf.toLocaleString("fr-FR")} FC` : `${l.price_usd} $`}</span>
          </p>
          <p>{l.commune}{l.landmark ? ` — ${l.landmark}` : ""}</p>
          <div className="tags">
            <span className="tag">{l.kind}</span>
            {l.has_water && <span className="tag">Eau</span>}
            {l.has_electricity && <span className="tag">Électricité</span>}
            {l.status === "rented" && <span className="tag st-rented">Déjà loué</span>}
          </div>
          <p className="desc">{l.description || "Pas de description."}</p>
        </div>
        <aside className="contact">
          <p>
            <strong>{l.landlord.name}</strong> {l.landlord.verified && 
            <span className="tag ok">Vérifié</span>}
            </p>
          <a className="btn" href={`tel:${l.landlord.phone}`}>Appeler</a>
          <a className="btn alt" target="_blank" rel="noreferrer"
             href={whatsappLink(l.landlord.phone, `Bonjour, je suis intéressé par « ${l.title} » vu sur MHLKots.`)}>
            WhatsApp
          </a>
          <button className="btn ghost" onClick={favorite}>{l.is_favorite ? "Dans mes favoris" : " Ajouter aux favoris"}</button>
          <button className="link" onClick={report}>Signaler cette annonce</button>
          {msg && <p className="muted">{msg}</p>}
        </aside>
      </div>

      {l.latitude != null && (
        <section>
          <div className="row between">
            <h2>Localisation</h2>
            <label>Distance depuis&nbsp;
              <select value={uniId} onChange={(e) => setUniId(e.target.value)}>
                <option value="">—</option>
                {unis.map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}
              </select>
            </label>
          </div>
          {l.distance_km != null && <p><strong>{l.distance_km} km</strong> à vol d'oiseau de {uni?.name}.</p>}
          <MapView position={[l.latitude, l.longitude]}
                   campusPos={uni && [uni.latitude, uni.longitude]} campusName={uni?.name} />
        </section>
      )}
    </article>
  );
}
