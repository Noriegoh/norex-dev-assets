const productGrid = document.querySelector("#product-grid");
const searchInput = document.querySelector("#asset-search");
const resultCount = document.querySelector("#results-count");
const emptyState = document.querySelector("#empty-state");
const filterContainer = document.querySelector(".filters");

let products = [];
let filterButtons = [];
let selectedCategory = "All";

function setText(selector, value) {
  document.querySelectorAll(selector).forEach((element) => {
    element.textContent = value;
  });
}

function renderFilters() {
  const categories = [...new Set(products.map((product) => product.category).filter(Boolean))].sort();
  const filters = [["All", "All assets"], ...categories.map((category) => [category, category])];
  filterButtons = filters.map(([category, label]) => {
    const button = document.createElement("button");
    button.className = "filter-button";
    button.type = "button";
    button.dataset.filter = category;
    button.textContent = label;
    button.setAttribute("aria-pressed", String(category === selectedCategory));
    button.classList.toggle("is-active", category === selectedCategory);
    button.addEventListener("click", () => {
      selectedCategory = category;
      renderFilters();
      renderProducts();
    });
    return button;
  });
  filterContainer.replaceChildren(...filterButtons);
}

function createProductCard(product) {
  const card = document.createElement("article");
  card.className = "product-card";

  const art = document.createElement("div");
  art.className = `product-art art-${product.art || "sky"}`;
  art.setAttribute("aria-hidden", "true");
  if (product.image) {
    const image = document.createElement("img");
    image.src = product.image;
    image.alt = "";
    image.loading = "lazy";
    art.append(image);
  }

  const symbol = document.createElement("span");
  symbol.className = "art-symbol";
  symbol.textContent = "NOREX / " + product.category.toUpperCase();
  art.append(symbol);

  if (product.badge) {
    const badge = document.createElement("span");
    badge.className = "product-badge";
    badge.textContent = product.badge;
    art.append(badge);
  }

  const info = document.createElement("div");
  info.className = "product-info";
  const category = document.createElement("span");
  category.className = "product-category";
  category.textContent = product.category;
  const title = document.createElement("h3");
  title.textContent = product.title;
  const subtitle = document.createElement("p");
  subtitle.className = "product-subtitle";
  subtitle.textContent = product.subtitle;
  const description = document.createElement("p");
  description.className = "product-description";
  description.textContent = product.description;

  const bottom = document.createElement("div");
  bottom.className = "card-bottom";
  const priceGroup = document.createElement("div");
  const priceLine = document.createElement("div");
  priceLine.className = "price-line";
  const price = document.createElement("div");
  price.className = "product-price";
  const discount = Number(product.discount);
  const hasDiscount = Number.isFinite(discount) && discount > 0 && discount <= 100;
  if (hasDiscount) {
    price.classList.add("is-discounted");
  }
  price.textContent = product.price;
  priceLine.append(price);
  if (hasDiscount) {
    if (product.originalPrice) {
      const originalPrice = document.createElement("span");
      originalPrice.className = "original-price";
      originalPrice.textContent = product.originalPrice;
      priceLine.append(originalPrice);
    }
    const discountBadge = document.createElement("span");
    discountBadge.className = "discount-badge";
    discountBadge.textContent = `${discount}% OFF`;
    priceLine.append(discountBadge);
  }
  priceGroup.append(priceLine);
  if (product.rating && product.ratingCount) {
    const rating = document.createElement("div");
    rating.className = "product-rating";
    const star = document.createElement("span");
    star.className = "star";
    star.textContent = "★ ";
    rating.append(star, `${product.rating} · ${product.ratingCount} reviews`);
    priceGroup.append(rating);
  }

  const link = document.createElement("a");
  link.className = "card-link";
  link.href = product.url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.textContent = "View asset ↗";
  link.setAttribute("aria-label", `View ${product.title} on the Unity Asset Store`);

  bottom.append(priceGroup, link);
  info.append(category, title);
  if (product.subtitle && product.subtitle.trim()) {
    info.append(subtitle);
  }
  info.append(description, bottom);
  card.append(art, info);
  return card;
}

function renderProducts() {
  const query = searchInput.value.trim().toLowerCase();
  const visibleProducts = products.filter((product) => {
    const matchesCategory = selectedCategory === "All" || product.category === selectedCategory;
    const searchableText = `${product.title} ${product.subtitle} ${product.description} ${product.category}`.toLowerCase();
    return matchesCategory && searchableText.includes(query);
  });

  productGrid.replaceChildren(...visibleProducts.map(createProductCard));
  resultCount.textContent = `${visibleProducts.length} ${visibleProducts.length === 1 ? "ASSET" : "ASSETS"}`;
  emptyState.hidden = visibleProducts.length !== 0;
}

async function loadCatalog() {
  const response = await fetch("./assets.json");
  if (!response.ok) {
    throw new Error(`Could not load assets.json (${response.status})`);
  }
  const catalog = await response.json();
  if (!Array.isArray(catalog.products)) {
    throw new Error("assets.json must contain a products array");
  }

  products = catalog.products;
  renderFilters();
  setText("[data-brand]", catalog.brand || "Norex Studios");
  setText("[data-eyebrow]", catalog.eyebrow || "");
  setText("[data-headline]", catalog.headline || "");
  setText("[data-intro]", catalog.intro || "");
  document.querySelectorAll("[data-publisher]").forEach((link) => {
    link.href = catalog.publisherUrl;
  });
  document.querySelector("[data-youtube]").href = catalog.youtubeUrl;
  document.querySelector("[data-discord]").href = catalog.discordUrl;
  const supportLink = document.querySelector("[data-support]");
  supportLink.href = `mailto:${catalog.supportEmail}`;
  supportLink.firstChild.textContent = "Contact support ";
  document.querySelector("#year").textContent = new Date().getFullYear();
  renderProducts();
}

searchInput.addEventListener("input", renderProducts);
loadCatalog().catch((error) => {
  console.error(error);
  resultCount.textContent = "CATALOG COULD NOT BE LOADED";
  emptyState.hidden = false;
  emptyState.querySelector("p").textContent = "We couldn't load the asset catalog. Please check assets.json and reload.";
});
