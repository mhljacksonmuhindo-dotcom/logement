import { Link } from "react-router-dom";
import { photoUrl, money } from "../api";

export default function ListingCard({ l, onFavorite, children }) {
  const photo = photoUrl(l.photos[0]);
  return (
    <article className="card">
      <Link to={`/annonce/${l.id}`} className="card-photo">
        {photo ? <img src={photo} alt={l.title} loading="lazy" /> : <span>Pas de photo</span>}
      </Link>
      <div className="card-body">
        <div className="row between">
          <strong className="price">{money(l)}<small> /mois</small></strong>
          {onFavorite && (
            <button className="icon" aria-label="Ajouter aux favoris" onClick={() => onFavorite(l)}>
              {l.is_favorite ? "♥" : "♡"}
            </button>
          )}
        </div>
        <Link to={`/annonce/${l.id}`} className="card-title">{l.title}</Link>
        <p className="muted">
          {l.commune}{l.landmark ? `, ${l.landmark}` : ""}
          {l.distance_km != null && ` — ${l.distance_km} km du campus`}
        </p>
        <div className="tags">
          <span className="tag">{l.kind}</span>
          {l.has_water && <span className="tag">Eau</span>}
          {l.has_electricity && <span className="tag">Électricité</span>}
          {l.landlord.verified && <span className="tag ok">Bailleur vérifié</span>}
          {l.status !== "approved" && <span className={`tag st-${l.status}`}>{l.status}</span>}
        </div>
        {children}
      </div>
    </article>
  );
}
