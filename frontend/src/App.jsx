import { Routes, Route, Link, NavLink, Navigate } from "react-router-dom";
import { useAuth } from "./AuthContext";
import Home from "./pages/Home";
import ListingDetail from "./pages/ListingDetail";
import CreateListing from "./pages/CreateListing";
import Auth from "./pages/Auth";
import Favorites from "./pages/Favorites";
import MyListings from "./pages/MyListings";
import Admin from "./pages/Admin";

function Guard({ roles, children }) {
  const { user, loading } = useAuth();
  if (loading) return <p className="muted">Chargement…</p>;
  if (!user) return <Navigate to="/connexion" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to="/" replace />;
  return children;
}

export default function App() {
  const { user, logout } = useAuth();
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">MHLKots</Link>
        <nav>
          <NavLink to="/">Annonces</NavLink>
          {user && <NavLink to="/favoris">Favoris</NavLink>}
          {user && ["landlord", "admin"].includes(user.role) && (
            <>
              <NavLink to="/mes-annonces">Mes annonces</NavLink>
              <NavLink to="/publier">Publier</NavLink>
            </>
          )}
          {user?.role === "admin" && <NavLink to="/admin">Admin</NavLink>}
          {user ? (
            <button className="link" onClick={logout}>Déconnexion ({user.name.split(" ")[0]})</button>
          ) : (
            <NavLink to="/connexion">Connexion</NavLink>
          )}
        </nav>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/annonce/:id" element={<ListingDetail />} />
          <Route path="/connexion" element={<Auth />} />
          <Route path="/favoris" element={<Guard><Favorites /></Guard>} />
          <Route path="/publier" element={<Guard roles={["landlord", "admin"]}><CreateListing /></Guard>} />
          <Route path="/mes-annonces" element={<Guard roles={["landlord", "admin"]}><MyListings /></Guard>} />
          <Route path="/admin" element={<Guard roles={["admin"]}><Admin /></Guard>} />
          <Route path="*" element={<p>Page introuvable.</p>} />
        </Routes>
      </main>
    </>
  );
}
