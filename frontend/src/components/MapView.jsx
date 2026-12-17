import { MapContainer, TileLayer, Marker, Popup, useMapEvents } from "react-leaflet";
import L from "leaflet";

const pin = L.divIcon({ className: "pin", iconSize: [18, 18], iconAnchor: [9, 9] });
const campus = L.divIcon({ className: "pin campus", iconSize: [18, 18], iconAnchor: [9, 9] });

const KINSHASA = [-4.4, 15.3];

export function MapView({ position, campusPos, campusName }) {
  return (
    <MapContainer center={position} zoom={14} className="map" scrollWheelZoom={false}>
      <TileLayer attribution="© OpenStreetMap" url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" />
      <Marker position={position} icon={pin} />
      {campusPos && (
        <Marker position={campusPos} icon={campus}>
          <Popup>{campusName}</Popup>
        </Marker>
      )}
    </MapContainer>
  );
}

function ClickHandler({ onPick }) {
  useMapEvents({ click: (e) => onPick(e.latlng.lat, e.latlng.lng) });
  return null;
}

export function MapPicker({ value, onChange }) {
  return (
    <MapContainer center={value || KINSHASA} zoom={value ? 15 : 12} className="map">
      <TileLayer attribution="© OpenStreetMap" url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" />
      <ClickHandler onPick={(lat, lng) => onChange([lat, lng])} />
      {value && <Marker position={value} icon={pin} />}
    </MapContainer>
  );
}
