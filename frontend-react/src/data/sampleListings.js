// Static sample dataset for the Browse page hero/filter demo.
// Kept separate from the chat assistant's live backend data.
export const LOCATIONS = ["Whitefield", "Indiranagar", "Koramangala", "HSR Layout", "JP Nagar", "MG Road"];
export const TYPES = ["Apartments", "Villas", "Houses", "Studios"];
export const PRICE_BANDS = [
  { label: "Under ₹30k", min: 0, max: 30000 },
  { label: "₹30k – 50k", min: 30000, max: 50000 },
  { label: "₹50k – 70k", min: 50000, max: 70000 },
  { label: "₹70k+", min: 70000, max: Infinity },
];

export const SAMPLE_LISTINGS = [
  {
    id: "em-1",
    title: "Designer master suite in Indiranagar",
    location: "Indiranagar",
    city: "Bangalore",
    price: 32000,
    type: "Apartments",
    beds: 2,
    baths: 2,
    sqft: 1200,
    furnished: true,
    image:
      "https://images.unsplash.com/photo-1616594039964-ae9021a400a0?auto=format&fit=crop&w=800&q=80",
  },
  {
    id: "em-2",
    title: "Bright 3BHK with balcony views",
    location: "Whitefield",
    city: "Bangalore",
    price: 45000,
    type: "Apartments",
    beds: 3,
    baths: 2,
    sqft: 1550,
    furnished: true,
    image:
      "https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=800&q=80",
  },
  {
    id: "em-3",
    title: "Independent villa near tech park",
    location: "Koramangala",
    city: "Bangalore",
    price: 68000,
    type: "Villas",
    beds: 4,
    baths: 3,
    sqft: 2600,
    furnished: false,
    image:
      "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?auto=format&fit=crop&w=800&q=80",
  },
  {
    id: "em-4",
    title: "Cozy studio close to metro",
    location: "MG Road",
    city: "Bangalore",
    price: 22000,
    type: "Studios",
    beds: 1,
    baths: 1,
    sqft: 650,
    furnished: true,
    image:
      "https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?auto=format&fit=crop&w=800&q=80",
  },
  {
    id: "em-5",
    title: "Family house with private garden",
    location: "JP Nagar",
    city: "Bangalore",
    price: 55000,
    type: "Houses",
    beds: 3,
    baths: 3,
    sqft: 2100,
    furnished: false,
    image:
      "https://images.unsplash.com/photo-1568605114967-8130f3a36994?auto=format&fit=crop&w=800&q=80",
  },
  {
    id: "em-6",
    title: "Modern 2BHK near HSR tech corridor",
    location: "HSR Layout",
    city: "Bangalore",
    price: 38000,
    type: "Apartments",
    beds: 2,
    baths: 2,
    sqft: 1100,
    furnished: true,
    image:
      "https://images.unsplash.com/photo-1502672260266-1c1ef2d93688?auto=format&fit=crop&w=800&q=80",
  },
];
