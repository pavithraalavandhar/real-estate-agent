import React from "react";
import { MapContainer, TileLayer, Marker, CircleMarker, Popup, useMap } from "react-leaflet";
import L from "leaflet";

function divIcon(emoji, bg) {
  return L.divIcon({
    className: "map-pin-icon",
    html: `<div class="map-pin" style="background:${bg}"><span>${emoji}</span></div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 28],
    popupAnchor: [0, -26],
  });
}

const centerIcon = divIcon("📍", "var(--ink-navy)");
const rentalIcon = divIcon("🔑", "var(--marigold-deep)");

function FitBounds({ points }) {
  const map = useMap();
  React.useEffect(() => {
    if (points.length > 1) {
      map.fitBounds(points, { padding: [30, 30] });
    } else if (points.length === 1) {
      map.setView(points[0], 14);
    }
  }, [points, map]);
  return null;
}

export default function MapView({ mapData }) {
  if (!mapData) return null;

  const center = mapData.center;
  const rentals = (mapData.rental_listings || []).filter((r) => r.lat && r.lon);
  const amenities = (mapData.amenities || []).filter((a) => a.lat && a.lon);

  if (!center && rentals.length === 0 && amenities.length === 0) return null;

  const initialCenter = center
    ? [center.lat, center.lon]
    : rentals.length
    ? [rentals[0].lat, rentals[0].lon]
    : [amenities[0].lat, amenities[0].lon];

  const allPoints = [
    ...(center ? [[center.lat, center.lon]] : []),
    ...rentals.map((r) => [r.lat, r.lon]),
    ...amenities.map((a) => [a.lat, a.lon]),
  ];

  return (
    <div className="map-card">
      <div className="map-legend">
        <span>
          <i className="legend-dot legend-dot-center" /> Searched area
        </span>
        <span>
          <i className="legend-dot legend-dot-rental" /> Rental listing
        </span>
        <span>
          <i className="legend-dot legend-dot-amenity" /> Nearby amenity
        </span>
      </div>
      <MapContainer center={initialCenter} zoom={13} scrollWheelZoom style={{ height: 360, width: "100%" }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <FitBounds points={allPoints} />

        {center && (
          <Marker position={[center.lat, center.lon]} icon={centerIcon}>
            <Popup>{center.label || "Searched area"}</Popup>
          </Marker>
        )}

        {rentals.map((r, i) => (
          <Marker key={`rental-${i}`} position={[r.lat, r.lon]} icon={rentalIcon}>
            <Popup>
              <strong>{r.title}</strong>
              <br />
              {r.price ? `₹${Number(r.price).toLocaleString("en-IN")}/mo` : "Price N/A"} · {r.bhk}
              {r.url && (
                <>
                  <br />
                  <a href={r.url} target="_blank" rel="noreferrer">
                    View listing
                  </a>
                </>
              )}
            </Popup>
          </Marker>
        ))}

        {amenities.map((a, i) => (
          <CircleMarker
            key={`amenity-${i}`}
            center={[a.lat, a.lon]}
            radius={6}
            pathOptions={{ color: "var(--marigold)", fillColor: "var(--marigold)", fillOpacity: 0.85 }}
          >
            <Popup>
              {a.name} {a.kinds ? `(${a.kinds})` : ""}
            </Popup>
          </CircleMarker>
        ))}
      </MapContainer>
    </div>
  );
}
