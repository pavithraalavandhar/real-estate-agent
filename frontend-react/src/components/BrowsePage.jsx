import React, { useMemo, useState } from "react";
import ListingCard from "./ListingCard.jsx";
import { LOCATIONS, TYPES, PRICE_BANDS, SAMPLE_LISTINGS } from "../data/sampleListings.js";
import { SearchIcon, ChatIcon, SearchIcon as MagnifierIcon, ShieldIcon, PinIcon as MapPinIcon, MailIcon } from "./EmIcons.jsx";

function StepCard({ icon, label, title, desc }) {
  return (
    <div className="em-step">
      <div className="em-step-icon">{icon}</div>
      <div className="em-step-label">{label}</div>
      <div className="em-step-title">{title}</div>
      <div className="em-step-desc">{desc}</div>
    </div>
  );
}

export default function BrowsePage({ onAskAi }) {
  const [query, setQuery] = useState("");
  const [location, setLocation] = useState("Any location");
  const [type, setType] = useState("All homes");
  const [priceBand, setPriceBand] = useState("Any price");

  const filtered = useMemo(() => {
    return SAMPLE_LISTINGS.filter((l) => {
      const matchesQuery =
        !query.trim() ||
        l.location.toLowerCase().includes(query.trim().toLowerCase()) ||
        l.city.toLowerCase().includes(query.trim().toLowerCase()) ||
        l.title.toLowerCase().includes(query.trim().toLowerCase());
      const matchesLocation = location === "Any location" || l.location === location;
      const matchesType = type === "All homes" || l.type === type;
      const band = PRICE_BANDS.find((b) => b.label === priceBand);
      const matchesPrice = !band || (l.price >= band.min && l.price < band.max);
      return matchesQuery && matchesLocation && matchesType && matchesPrice;
    });
  }, [query, location, type, priceBand]);

  const hasActiveFilters =
    location !== "Any location" || type !== "All homes" || priceBand !== "Any price" || query.trim();

  const clearFilters = () => {
    setLocation("Any location");
    setType("All homes");
    setPriceBand("Any price");
    setQuery("");
  };

  return (
    <>
      {/* ---------- Hero ---------- */}
      <section className="em-hero">
        <div className="em-eyebrow">AI-POWERED REAL ESTATE</div>
        <h1>Find a home that actually fits your life</h1>
        <p className="em-hero-sub">
          Tell us your budget, commute, and must-haves. EstateMind scans listings, neighborhoods,
          and transit to surface the places worth visiting.
        </p>

        <div className="em-search">
          <span className="em-search-icon">
            <MapPinIcon size={18} />
          </span>
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search a locality or city"
          />
          <button className="em-btn em-btn-primary" type="button">
            <SearchIcon size={15} /> Search
          </button>
        </div>

        <div className="em-stats">
          <div className="em-stat">
            <div className="em-stat-num">12,400+</div>
            <div className="em-stat-label">Active listings</div>
          </div>
          <div className="em-stat">
            <div className="em-stat-num">48</div>
            <div className="em-stat-label">Cities covered</div>
          </div>
          <div className="em-stat">
            <div className="em-stat-num">4.9</div>
            <div className="em-stat-label">User rating</div>
          </div>
        </div>
      </section>

      {/* ---------- Filters ---------- */}
      <section className="em-section">
        <div className="em-filters-head">
          <div className="em-filters-count">{filtered.length} HOME{filtered.length === 1 ? "" : "S"} AVAILABLE</div>
          {hasActiveFilters && (
            <button className="em-clear-filters" onClick={clearFilters} type="button">
              Clear filters
            </button>
          )}
        </div>

        <div className="em-filter-row">
          <span className="em-filter-label">Location</span>
          <div className="em-pills">
            <button
              className={`em-pill ${location === "Any location" ? "active" : ""}`}
              onClick={() => setLocation("Any location")}
              type="button"
            >
              Any location
            </button>
            {LOCATIONS.map((loc) => (
              <button
                key={loc}
                className={`em-pill ${location === loc ? "active" : ""}`}
                onClick={() => setLocation(loc)}
                type="button"
              >
                {loc}
              </button>
            ))}
          </div>
        </div>

        <div className="em-filter-row">
          <span className="em-filter-label">Type</span>
          <div className="em-pills">
            <button
              className={`em-pill ${type === "All homes" ? "active" : ""}`}
              onClick={() => setType("All homes")}
              type="button"
            >
              All homes
            </button>
            {TYPES.map((t) => (
              <button
                key={t}
                className={`em-pill ${type === t ? "active" : ""}`}
                onClick={() => setType(t)}
                type="button"
              >
                {t}
              </button>
            ))}
          </div>
        </div>

        <div className="em-filter-row">
          <span className="em-filter-label">Price</span>
          <div className="em-pills">
            <button
              className={`em-pill ${priceBand === "Any price" ? "active" : ""}`}
              onClick={() => setPriceBand("Any price")}
              type="button"
            >
              Any price
            </button>
            {PRICE_BANDS.map((b) => (
              <button
                key={b.label}
                className={`em-pill ${priceBand === b.label ? "active" : ""}`}
                onClick={() => setPriceBand(b.label)}
                type="button"
              >
                {b.label}
              </button>
            ))}
          </div>
        </div>
      </section>

      {/* ---------- Listings ---------- */}
      <section className="em-section em-listings-heading">
        <h2>Matching listings</h2>
        <p>
          {filtered.length} home{filtered.length === 1 ? "" : "s"} matching your filters.
        </p>
        {filtered.length ? (
          <div className="em-listing-grid">
            {filtered.map((l) => (
              <ListingCard key={l.id} listing={l} />
            ))}
          </div>
        ) : (
          <div className="em-empty">No homes match those filters yet — try widening your search.</div>
        )}
      </section>

      {/* ---------- How it works ---------- */}
      <section className="em-section em-how">
        <div className="em-how-head">
          <div className="em-eyebrow" style={{ display: "inline-block" }}>
            How it works
          </div>
          <h2 style={{ fontSize: 32, fontWeight: 800, margin: 0 }}>Three steps to the right home</h2>
        </div>
        <div className="em-steps">
          <StepCard
            icon={<ChatIcon size={20} />}
            label="Step 1"
            title="Describe your move"
            desc="Share budget, commute, schools, pets, or lifestyle in plain language."
          />
          <StepCard
            icon={<MagnifierIcon size={20} />}
            label="Step 2"
            title="AI scans the market"
            desc="We match listings, neighborhoods, transit, and amenities in real time."
          />
          <StepCard
            icon={<MapPinIcon size={20} />}
            label="Step 3"
            title="Visit the right places"
            desc="Shortlist homes, compare on a map, and book viewings with one click."
          />
        </div>
      </section>

      {/* ---------- Trust ---------- */}
      <section className="em-section">
        <div className="em-trust">
          <h2>Why home seekers trust EstateMind</h2>
          <div className="em-trust-list">
            <div className="em-trust-item">
              <div className="em-trust-icon">
                <ShieldIcon size={18} />
              </div>
              <div>
                <h3>Verified listings</h3>
                <p>Every listing is cross-checked before it reaches your feed.</p>
              </div>
            </div>
            <div className="em-trust-item">
              <div className="em-trust-icon">
                <MapPinIcon size={18} />
              </div>
              <div>
                <h3>Commute-aware matching</h3>
                <p>Distance to work, school, and transit is part of every recommendation.</p>
              </div>
            </div>
            <div className="em-trust-item">
              <div className="em-trust-icon">
                <ChatIcon size={18} />
              </div>
              <div>
                <h3>Natural language search</h3>
                <p>No forms. Just say "2BHK near good schools under ₹30k" and we handle the rest.</p>
              </div>
            </div>
          </div>
          <div className="em-trust-stats">
            <div className="em-trust-stat">
              <div className="num">94%</div>
              <div className="label">Match accuracy</div>
            </div>
            <div className="em-trust-stat">
              <div className="num">2.4x</div>
              <div className="label">Faster search</div>
            </div>
            <div className="em-trust-stat">
              <div className="num">12k+</div>
              <div className="label">Homes found</div>
            </div>
          </div>
        </div>
      </section>

      {/* ---------- Footer ---------- */}
      <footer className="em-footer">
        <div className="em-footer-inner">
          <div className="em-footer-about">
            <div className="em-brand">
              <span className="em-brand-mark">
                <MapPinIcon size={16} />
              </span>
              EstateMind
            </div>
            <p>
              AI-powered real estate search that understands budget, commute, and lifestyle — so
              you spend less time browsing and more time visiting homes that matter.
            </p>
            <div className="em-subscribe">
              <MailIcon size={16} />
              <input placeholder="Enter your email" />
              <button className="em-btn em-btn-primary" type="button">
                Subscribe →
              </button>
            </div>
          </div>
          <div className="em-footer-col">
            <h4>Discover</h4>
            <ul>
              <li><a href="#">Buy a home</a></li>
              <li><a href="#">Rent a home</a></li>
              <li><a href="#">New projects</a></li>
              <li><a href="#">Neighborhood guides</a></li>
            </ul>
          </div>
          <div className="em-footer-col">
            <h4>Company</h4>
            <ul>
              <li><a href="#">About us</a></li>
              <li><a href="#">Careers</a></li>
              <li><a href="#">Press</a></li>
              <li><a href="#">Contact</a></li>
            </ul>
          </div>
          <div className="em-footer-col">
            <h4>Resources</h4>
            <ul>
              <li><a href="#">Help center</a></li>
              <li><a href="#">Privacy policy</a></li>
              <li><a href="#">Terms of service</a></li>
              <li><a href="#">Sitemap</a></li>
            </ul>
          </div>
        </div>
        <div className="em-footer-bottom">
          <span>© 2026 EstateMind. All rights reserved.</span>
          <span>Built with AI for modern home seekers.</span>
        </div>
      </footer>
    </>
  );
}
