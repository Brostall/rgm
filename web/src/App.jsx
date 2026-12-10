import { useCallback, useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";

const SPB = { lon: 30.3141, lat: 59.9386 };

/** City + inner suburbs. Wide enough to zoom out on a large screen, not the whole oblast. */
const SPB_MAX_BOUNDS = [
  [29.35, 59.55],
  [31.05, 60.28],
];

const CATEGORIES = [
  { id: "all", label: "все" },
  { id: "concert", label: "концерты" },
  { id: "lecture", label: "лекции" },
  { id: "exhibition", label: "выставки" },
  { id: "other", label: "другое" },
];

const CATEGORY_LABEL = {
  concert: "концерт",
  lecture: "лекция",
  exhibition: "выставка",
  other: "другое",
};

const SOURCE_LABEL = {
  timepad: "TimePad",
  seed: "демо-данные",
};

/** Drawn icons from OpenMoji (openmoji.org), not system emoji. */
const CATEGORY_ICON = {
  concert: "/icons/guitar.svg",
  exhibition: "/icons/palette.svg",
  lecture: "/icons/books.svg",
  other: "/icons/ticket.svg",
};

function categoryIcon(category) {
  return CATEGORY_ICON[category] ?? CATEGORY_ICON.other;
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => {
    const map = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
    return map[char];
  });
}

const PIN_OFFSET = {
  concert: [0, 0],
  lecture: [0.00042, 0.00018],
  exhibition: [-0.00042, 0.00018],
  other: [0, -0.00022],
};

function hasMapPoint(event) {
  return Number.isFinite(event?.lat) && Number.isFinite(event?.lon);
}

function pinLngLat(lon, lat, category) {
  const [dLon, dLat] = PIN_OFFSET[category] ?? [0, 0];
  return [lon + dLon, lat + dLat];
}

function formatWhen(iso) {
  if (!iso) {
    return "время не указано";
  }
  return new Intl.DateTimeFormat("ru-RU", {
    timeZone: "Europe/Moscow",
    day: "numeric",
    month: "short",
    weekday: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(iso));
}

function formatPrice(event) {
  if (event?.is_free) {
    return "бесплатно";
  }
  const min = event?.price_min;
  const max = event?.price_max;
  if (min == null && max == null) {
    return "цена не указана";
  }
  if (min != null && max != null && min !== max) {
    return `${Math.round(min)}–${Math.round(max)} ₽`;
  }
  return `${Math.round(min ?? max)} ₽`;
}

function sourceCaption(source) {
  return SOURCE_LABEL[source] ?? source ?? "неизвестно";
}

function isPublicEventUrl(url) {
  if (!url) {
    return false;
  }
  try {
    const parsed = new URL(url);
    if (!["http:", "https:"].includes(parsed.protocol)) {
      return false;
    }
    const host = parsed.hostname.toLowerCase();
    if (host === "example.invalid" || host.endsWith(".example.invalid")) {
      return false;
    }
    return true;
  } catch {
    return false;
  }
}

async function fetchEvent(id) {
  const res = await fetch(`/api/events/${id}`);
  if (!res.ok) {
    return null;
  }
  return res.json();
}

export default function App() {
  const mapNode = useRef(null);
  const mapRef = useRef(null);
  const popupRef = useRef(null);
  const photoMarkersRef = useRef([]);
  const [category, setCategory] = useState("all");
  const [freeOnly, setFreeOnly] = useState(false);
  const [query, setQuery] = useState("");
  const [events, setEvents] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [detail, setDetail] = useState(null);
  const [apiOk, setApiOk] = useState(null);
  const showOnMapRef = useRef(() => {});

  const openDetails = useCallback(async (eventOrId) => {
    if (eventOrId && typeof eventOrId === "object" && eventOrId.title) {
      setDetail(eventOrId);
      const id = eventOrId.id == null ? null : Number(eventOrId.id);
      if (id) {
        const full = await fetchEvent(id);
        if (full) {
          setDetail(full);
        }
      }
      return;
    }
    const id = Number(eventOrId);
    if (!id) {
      return;
    }
    const full = await fetchEvent(id);
    if (full) {
      setDetail(full);
    }
  }, []);

  const showEventOnMap = useCallback(
    async (event) => {
      const map = mapRef.current;
      const id = event?.id == null ? null : Number(event.id);
      let full = event;
      if (id) {
        const loaded = await fetchEvent(id);
        if (loaded) {
          full = loaded;
        }
      }
      setSelectedId(id);
      if (!map || !hasMapPoint(full)) {
        await openDetails(full);
        return;
      }
      const center = [full.lon, full.lat];
      const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      if (reduceMotion) {
        map.jumpTo({ center, zoom: Math.max(map.getZoom(), 14) });
      } else {
        map.flyTo({ center, zoom: Math.max(map.getZoom(), 14), duration: 700, essential: true });
      }
      popupRef.current?.remove();
      const popup = new maplibregl.Popup({
        closeButton: true,
        maxWidth: "300px",
        offset: 18,
        className: "hud-popup",
      })
        .setLngLat(center)
        .setHTML(
          `<button type="button" class="hud-popup-hit">
            <img class="hud-popup-icon" src="${categoryIcon(full.category)}" alt="" />
            <strong>${escapeHtml(full.title)}</strong>
            <span class="hud-popup-meta">${escapeHtml(formatWhen(full.starts_at))} · ${escapeHtml(formatPrice(full))}</span>
            <span class="hud-popup-addr">${escapeHtml(full.address || "адрес не указан")}</span>
            <span class="hud-popup-more">подробнее</span>
          </button>`,
        )
        .addTo(map);
      popup.getElement()?.querySelector(".hud-popup-hit")?.addEventListener("click", (clickEvent) => {
        clickEvent.preventDefault();
        openDetails(full);
      });
      popupRef.current = popup;
    },
    [openDetails],
  );
  showOnMapRef.current = showEventOnMap;

  useEffect(() => {
    if (!mapNode.current || mapRef.current) {
      return undefined;
    }
    const map = new maplibregl.Map({
      container: mapNode.current,
      style: "/map-style.json",
      center: [SPB.lon, SPB.lat],
      zoom: 12.15,
      minZoom: 9,
      maxZoom: 16,
      maxBounds: SPB_MAX_BOUNDS,
      maxBoundsViscosity: 0.8,
      renderWorldCopies: false,
      pitch: 0,
      bearing: 0,
      dragRotate: false,
      pitchWithRotate: false,
      attributionControl: true,
    });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false, visualizePitch: false }), "bottom-right");
    map.on("load", () => {
      map.resize();
      if (!map.getSource("events")) {
        map.addSource("events", {
          type: "geojson",
          data: { type: "FeatureCollection", features: [] },
        });
        map.addLayer({
          id: "events-dots",
          type: "circle",
          source: "events",
          paint: {
            "circle-radius": 3,
            "circle-color": "#3df0ff",
            "circle-opacity": 0.35,
          },
        });
        map.on("mouseenter", "events-dots", () => {
          map.getCanvas().style.cursor = "pointer";
        });
        map.on("mouseleave", "events-dots", () => {
          map.getCanvas().style.cursor = "";
        });
        map.on("click", "events-dots", (event) => {
          const feature = event.features?.[0];
          if (!feature) {
            return;
          }
          const props = feature.properties ?? {};
          const [lon, lat] = feature.geometry.coordinates;
          showOnMapRef.current({
            id: props.id,
            title: props.title,
            address: props.address,
            lat,
            lon,
          });
        });
      }
    });
    mapRef.current = map;
    return () => {
      popupRef.current?.remove();
      popupRef.current = null;
      photoMarkersRef.current.forEach((marker) => marker.remove());
      photoMarkersRef.current = [];
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const health = await fetch("/health");
        if (!cancelled) {
          setApiOk(health.ok);
        }
        const params = new URLSearchParams();
        if (category !== "all") {
          params.set("category", category);
        }
        if (freeOnly) {
          params.set("is_free", "true");
        }
        if (query.trim()) {
          params.set("q", query.trim());
        }
        const qs = params.toString();
        const suffix = qs ? `?${qs}` : "";
        const [listRes, geoRes] = await Promise.all([
          fetch(`/api/events${suffix}`),
          fetch(`/api/events/geo${suffix}`),
        ]);
        if (!listRes.ok) {
          return;
        }
        const data = await listRes.json();
        if (!cancelled) {
          setEvents(data.values ?? []);
        }
        if (geoRes.ok) {
          const geo = await geoRes.json();
          const map = mapRef.current;
          const apply = () => {
            const source = map?.getSource("events");
            if (source && "setData" in source) {
              source.setData(geo);
            }
            photoMarkersRef.current.forEach((marker) => marker.remove());
            photoMarkersRef.current = [];
            if (!map) {
              return;
            }
            for (const feature of geo.features ?? []) {
              const props = feature.properties ?? {};
              const coords = feature.geometry?.coordinates;
              if (!coords || coords.length < 2) {
                continue;
              }
              const el = document.createElement("button");
              el.type = "button";
              el.className = `map-pin cat-${props.category ?? "other"}`;
              el.setAttribute("aria-label", props.title ?? "событие");
              const img = document.createElement("img");
              img.src = categoryIcon(props.category);
              img.alt = "";
              el.appendChild(img);
              el.addEventListener("click", (clickEvent) => {
                clickEvent.stopPropagation();
                showOnMapRef.current({
                  id: props.id,
                  title: props.title,
                  address: props.address,
                  lat: coords[1],
                  lon: coords[0],
                  image_url: props.image_url,
                  category: props.category,
                });
              });
              const marker = new maplibregl.Marker({ element: el, anchor: "bottom" })
                .setLngLat(pinLngLat(coords[0], coords[1], props.category))
                .addTo(map);
              photoMarkersRef.current.push(marker);
            }
          };
          if (map?.isStyleLoaded()) {
            apply();
          } else {
            map?.once("load", apply);
          }
        }
      } catch {
        if (!cancelled) {
          setApiOk(false);
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [category, freeOnly, query]);

  useEffect(() => {
    if (!detail) {
      return undefined;
    }
    const onKey = (event) => {
      if (event.key === "Escape") {
        setDetail(null);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [detail]);

  return (
    <div className="shell">
      <div className="scanlines" aria-hidden="true" />
      <header className="hud-top">
        <div className="brand">
          <pre className="brand-ascii" aria-hidden="true">{` ____  __  __   ____
|  _ \\|  \\/  | / ___|
| |_) | |\\/| || |  _
|  _ <| |  | || |_| |
|_| \\_\\|_|  |_| \\____|`}</pre>
          <h1 className="brand-copy">
            <span className="visually-hidden">RMG</span>
            <span className="brand-title">Ритм моего города</span>
            <span className="brand-sub">Санкт-Петербург · афиша</span>
          </h1>
        </div>
        <label className="search">
          <span>поиск</span>
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="концерт, лекция, район…"
          />
        </label>
        <div className={`link-status ${apiOk === true ? "ok" : apiOk === false ? "bad" : ""}`}>
          {apiOk === true ? "онлайн" : apiOk === false ? "нет связи" : "…"}
        </div>
      </header>

      <aside className="hud-left">
        <p className="panel-kicker">фильтры</p>
        <div className="chips">
          {CATEGORIES.map((item) => (
            <button
              key={item.id}
              type="button"
              className={category === item.id ? "chip on" : "chip"}
              onClick={() => setCategory(item.id)}
            >
              {item.label}
            </button>
          ))}
        </div>
        <label className="toggle">
          <input
            type="checkbox"
            checked={freeOnly}
            onChange={(e) => setFreeOnly(e.target.checked)}
          />
          только бесплатные
        </label>
        <p className="hint">гитара — концерт · палитра — выставка · книги — лекция</p>
      </aside>

      <div className="map-wrap">
        <div ref={mapNode} className="map" />
        <div className="map-frame" />
        <p className="map-city-plate">
          <span className="map-city-name">Санкт-Петербург</span>
          <span className="map-city-sub">карта событий</span>
        </p>
      </div>

      <aside className="hud-right">
        <p className="panel-kicker">лента / {events.length}</p>
        {events.length === 0 ? (
          <article className="empty-card">
            <p>событий нет</p>
            <p>Измените фильтр или повторите позже.</p>
          </article>
        ) : (
          events.map((event) => {
            const onMap = hasMapPoint(event);
            const selected = selectedId === event.id;
            return (
              <article key={event.id}>
                <button
                  type="button"
                  className={`event-card${selected ? " on" : ""}${onMap ? "" : " off-map"}`}
                  onClick={() => showEventOnMap(event)}
                  aria-current={selected ? "true" : undefined}
                  aria-label={
                    onMap
                      ? `Показать на карте: ${event.title}`
                      : `${event.title}. Нет точки на карте`
                  }
                >
                  <p className="event-cat">
                    <img className="cat-icon" src={categoryIcon(event.category)} alt="" />
                    {CATEGORY_LABEL[event.category] ?? event.category}
                  </p>
                  <h2>{event.title}</h2>
                  <p>{formatWhen(event.starts_at)} · {formatPrice(event)}</p>
                  <p>{event.address || "адрес не указан"}</p>
                  {!onMap ? <p className="event-no-pin">нет метки на карте</p> : null}
                </button>
              </article>
            );
          })
        )}
      </aside>

      {detail ? (
        <div className="detail-scrim" role="presentation" onClick={() => setDetail(null)}>
          <article
            className="detail-card"
            role="dialog"
            aria-modal="true"
            aria-labelledby="detail-title"
            onClick={(event) => event.stopPropagation()}
          >
            <p className="event-cat">
              <img className="cat-icon" src={categoryIcon(detail.category)} alt="" />
              {CATEGORY_LABEL[detail.category] ?? detail.category}
            </p>
            <h2 id="detail-title">{detail.title}</h2>
            {detail.description ? <p className="detail-desc">{detail.description}</p> : null}
            <dl className="detail-meta">
              <div>
                <dt>когда</dt>
                <dd>
                  {formatWhen(detail.starts_at)}
                  {detail.ends_at ? ` — ${formatWhen(detail.ends_at)}` : ""}
                </dd>
              </div>
              <div>
                <dt>цена</dt>
                <dd>{formatPrice(detail)}</dd>
              </div>
              <div>
                <dt>где</dt>
                <dd>
                  {detail.address || "не указан"}
                  {detail.district &&
                  !(detail.address || "").toLowerCase().includes(String(detail.district).toLowerCase())
                    ? ` · ${detail.district}`
                    : ""}
                </dd>
              </div>
              <div>
                <dt>источник</dt>
                <dd>{sourceCaption(detail.source)}</dd>
              </div>
            </dl>
            <div className="detail-actions">
              {isPublicEventUrl(detail.url) ? (
                <a className="detail-link" href={detail.url} target="_blank" rel="noreferrer">
                  страница события
                </a>
              ) : null}
              <button type="button" className="chip" onClick={() => setDetail(null)}>
                закрыть
              </button>
            </div>
          </article>
        </div>
      ) : null}
    </div>
  );
}
