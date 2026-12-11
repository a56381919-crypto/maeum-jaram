/* 마음자람홈스쿨 · 도서 검색 프록시 (Vercel Serverless Function)
 *
 * 왜 프록시가 필요한가:
 *  - Google Books API(v1)는 CORS 를 허용하지만, 키 없이 쓰면 하루 요청 한도(익명 프로젝트)에 쉽게 걸린다.
 *  - 구형 Google Books GData 피드(books.google.com/books/feeds)는 키 없이 한국 도서 검색이 잘 되지만 CORS 헤더가 없어
 *    브라우저에서 직접 부를 수 없다. → 서버에서 대신 불러 준다.
 *  - Open Library 는 CORS 가 열려 있지만 한국 도서 수록이 거의 없다(보조용).
 *
 * 키 없이 바로 동작하며, 필요하면 환경변수로 키를 붙일 수 있다(선택).
 *   GOOGLE_BOOKS_API_KEY  구글 북스 API 키
 *   ALADIN_TTB_KEY        알라딘 TTB 키 (있으면 한국 도서 검색을 알라딘으로 보강)
 *
 * GET /api/books?q=몽실언니        GET /api/books?q=9788936401092 (ISBN)
 * 응답: { ok, query, isbn, source, items:[{title, author, publisher, isbn, pages, category, cover, published, link}] }
 */

const UA = 'maeum-jaram-bookshelf/1.0 (+https://maeum-jaram.vercel.app)';
const TIMEOUT = 6000;

function digitsOf(q) {
  const d = String(q || '').replace(/[^0-9Xx]/g, '').toUpperCase();
  return /^(97[89]\d{10}|\d{9}[\dX])$/.test(d) ? d : '';
}

function clean(s) {
  return String(s == null ? '' : s)
    .replace(/<!\[CDATA\[(.*?)\]\]>/g, '$1')
    .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'").replace(/&amp;/g, '&')
    .replace(/\s+/g, ' ')
    .trim();
}

async function get(url, as) {
  const ctl = new AbortController();
  const tm = setTimeout(() => ctl.abort(), TIMEOUT);
  try {
    const r = await fetch(url, { signal: ctl.signal, headers: { 'user-agent': UA, accept: as === 'json' ? 'application/json' : '*/*' } });
    if (!r.ok) return null;
    return as === 'json' ? await r.json() : await r.text();
  } catch (e) {
    return null;
  } finally {
    clearTimeout(tm);
  }
}

const gCover = id => (id ? `https://books.google.com/books/content?id=${encodeURIComponent(id)}&printsec=frontcover&img=1&zoom=2` : '');

/* ---------- 1) Google Books API v1 ---------- */
async function googleV1(q, isbn) {
  const key = process.env.GOOGLE_BOOKS_API_KEY;
  const term = isbn ? `isbn:${isbn}` : q;
  const url = `https://www.googleapis.com/books/v1/volumes?q=${encodeURIComponent(term)}&maxResults=20&printType=books&country=KR`
    + (key ? `&key=${encodeURIComponent(key)}` : '');
  const j = await get(url, 'json');
  if (!j || !Array.isArray(j.items)) return { items: [], error: j && j.error ? j.error.message : '' };
  const items = j.items.map(it => {
    const v = it.volumeInfo || {};
    const ids = Array.isArray(v.industryIdentifiers) ? v.industryIdentifiers : [];
    const isbn13 = (ids.find(x => x.type === 'ISBN_13') || {}).identifier || '';
    const isbn10 = (ids.find(x => x.type === 'ISBN_10') || {}).identifier || '';
    let cover = (v.imageLinks && (v.imageLinks.thumbnail || v.imageLinks.smallThumbnail)) || '';
    cover = cover.replace(/^http:\/\//, 'https://').replace(/&edge=curl/, '');
    return {
      title: clean(v.title) + (v.subtitle ? ' ' + clean(v.subtitle) : ''),
      author: clean((v.authors || []).join(', ')),
      publisher: clean(v.publisher),
      isbn: isbn13 || isbn10,
      pages: Number(v.pageCount) || 0,
      category: clean((v.categories || [])[0]),
      cover,
      published: clean(v.publishedDate),
      link: clean(v.infoLink)
    };
  }).filter(x => x.title);
  return { items };
}

/* ---------- 2) Google Books GData 피드 (키 불필요 · 한국 도서 강함) ---------- */
function parseGData(xml) {
  const out = [];
  const entries = String(xml || '').match(/<entry>[\s\S]*?<\/entry>/g) || [];
  for (const e of entries) {
    const pick = re => { const m = e.match(re); return m ? clean(m[1]) : ''; };
    const all = re => {
      re.lastIndex = 0;
      const found = [];
      let m;
      while ((m = re.exec(e)) !== null) {
        found.push(clean(m[1]));
        if (m.index === re.lastIndex) re.lastIndex++;
      }
      return found;
    };
    const idm = e.match(/<dc:identifier>([^<]+)<\/dc:identifier>/);
    const id = idm ? clean(idm[1]) : '';
    const isbns = all(/<dc:identifier>ISBN:([^<]+)<\/dc:identifier>/g);
    const fmt = pick(/<dc:format>([^<]+)<\/dc:format>/);
    const pages = Number((fmt.match(/(\d+)\s*pages/) || [])[1]) || 0;
    const title = all(/<dc:title>([^<]+)<\/dc:title>/g)[0] || '';
    if (!title) continue;
    const authors = all(/<dc:creator>([^<]+)<\/dc:creator>/g);
    out.push({
      title,
      author: authors.join(', '),
      publisher: pick(/<dc:publisher>([^<]+)<\/dc:publisher>/),
      isbn: isbns.find(x => x.length === 13 && /^97[89]/.test(x)) || isbns[0] || '',
      pages,
      category: '',
      cover: gCover(/^[A-Za-z0-9_-]{12}$/.test(id) ? id : ''),
      published: pick(/<dc:date>([^<]+)<\/dc:date>/),
      link: `https://books.google.com/books?id=${encodeURIComponent(id)}`
    });
  }
  return out;
}
async function googleGData(q, isbn) {
  const term = isbn ? `isbn:${isbn}` : q;
  const xml = await get(`https://books.google.com/books/feeds/volumes?q=${encodeURIComponent(term)}&max-results=20`, 'text');
  return parseGData(xml);
}

/* ---------- 3) Open Library (CORS 열림 · 한국 도서 거의 없음 · 보조) ---------- */
async function openLibrary(q) {
  const j = await get(`https://openlibrary.org/search.json?q=${encodeURIComponent(q)}&limit=20&fields=title,author_name,publisher,first_publish_year,number_of_pages_median,isbn,cover_i,key`, 'json');
  if (!j || !Array.isArray(j.docs)) return [];
  return j.docs.map(d => ({
    title: clean(d.title),
    author: clean((d.author_name || []).slice(0, 3).join(', ')),
    publisher: clean((d.publisher || [])[0]),
    isbn: (d.isbn || []).find(x => String(x).length === 13) || (d.isbn || [])[0] || '',
    pages: Number(d.number_of_pages_median) || 0,
    category: '',
    cover: d.cover_i ? `https://covers.openlibrary.org/b/id/${d.cover_i}-M.jpg` : '',
    published: d.first_publish_year ? String(d.first_publish_year) : '',
    link: d.key ? `https://openlibrary.org${d.key}` : ''
  })).filter(x => x.title);
}

/* ---------- 4) 알라딘 TTB (키가 있을 때만 · 한국 도서 최고 품질) ---------- */
async function aladin(q, isbn) {
  const key = process.env.ALADIN_TTB_KEY;
  if (!key) return [];
  const term = isbn ? `isbn=${encodeURIComponent(isbn)}` : `Query=${encodeURIComponent(q)}`;
  const url = `http://www.aladin.co.kr/ttb/api/ItemSearch.aspx?ttbkey=${encodeURIComponent(key)}&${term}&MaxResults=20&output=js&Version=20131101&Cover=Big`;
  const j = await get(url, 'json');
  if (!j || !Array.isArray(j.item)) return [];
  return j.item.map(it => ({
    title: clean(it.title).replace(/\s*-\s*[^-]*$/, ''),
    author: clean(it.author).replace(/\s*지음|\s*글|\s*그림/g, ''),
    publisher: clean(it.publisher),
    isbn: clean(it.isbn13) || clean(it.isbn),
    pages: Number(it.subInfo && it.subInfo.itemPage) || 0,
    category: clean(it.categoryName || '').split('>').pop().trim(),
    cover: clean(it.cover).replace(/^http:\/\//, 'https://'),
    published: clean(it.pubDate),
    link: clean(it.link)
  })).filter(x => x.title);
}

/* 표지가 'image not available' 자리 그림인 경우 걸러 낸다 (구글 북스는 자리 표지를 1~2KB PNG 로 준다) */
async function coverSize(url) {
  const ctl = new AbortController();
  const tm = setTimeout(() => ctl.abort(), 2500);
  try {
    const r = await fetch(url, { method: 'HEAD', signal: ctl.signal, headers: { 'user-agent': UA } });
    if (!r.ok) return 0;
    const len = Number(r.headers.get('content-length') || 0);
    return len > 0 ? len : -1;
  } catch (e) {
    return -1;
  } finally {
    clearTimeout(tm);
  }
}
async function verifyCovers(items) {
  await Promise.all(items.map(async it => {
    if (!it.cover || !/books\.google\.com\/books\/content/.test(it.cover)) return;
    const probe = it.cover.replace('zoom=2', 'zoom=1'); // 자리 표지는 zoom=1 에서 1~2KB
    const len = await coverSize(probe);
    if (len === 0 || (len > 0 && len < 3000)) it.cover = '';
  }));
  return items;
}

module.exports = async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET,OPTIONS');
  if (req.method === 'OPTIONS') { res.status(204).end(); return; }
  const raw = String((req.query && req.query.q) || '').trim().slice(0, 120);
  if (!raw) { res.status(400).json({ ok: false, error: 'q_required' }); return; }
  const isbn = digitsOf(raw);

  const tried = [];
  let items = [];
  let source = '';

  const take = (list, name) => {
    const arr = Array.isArray(list) ? list : (list && Array.isArray(list.items) ? list.items : []);
    tried.push(`${name}:${arr.length}`);
    if (!items.length && arr.length) { items = arr; source = name; }
    return arr.length;
  };

  take(await aladin(raw, isbn), 'aladin');
  if (!items.length) take(await googleV1(raw, isbn), 'google');
  if (items.length < 3) {
    const extra = await googleGData(raw, isbn);
    tried.push(`gdata:${extra.length}`);
    if (extra.length) {
      const seen = new Set(items.map(x => (x.isbn || x.title).replace(/\s/g, '')));
      const add = extra.filter(x => !seen.has((x.isbn || x.title).replace(/\s/g, '')));
      if (!items.length) { items = add.length ? add : extra; source = 'google-gdata'; }
      else items = items.concat(add).slice(0, 20);
    }
  }
  if (!items.length) take(await openLibrary(raw), 'openlibrary');

  // 표지가 없거나 빈 항목 정리 + 중복 제거
  const seen = new Set();
  items = items.filter(x => {
    const k = (x.isbn || x.title).replace(/\s/g, '').toLowerCase();
    if (!k || seen.has(k)) return false;
    seen.add(k);
    return true;
  });
  // 제목이 검색어와 맞는 책을 먼저, 그 안에서 정보가 갖춰진 책(저자·출판사·쪽수·ISBN)을 앞으로 — 구글 순서는 그 안에서 유지
  const norm = s => String(s || '').toLowerCase().replace(/[\s\-_()\[\]{}·:,.!?'"]/g, '');
  const qn = norm(isbn || raw);
  const relevance = x => {
    if (!qn) return 0;
    const t = norm(x.title);
    if (t === qn) return 3;
    if (t.startsWith(qn)) return 2;
    if (t.includes(qn)) return 1;
    return 0;
  };
  const score = x => relevance(x) * 10 + (x.author ? 2 : 0) + (Number(x.pages) > 0 ? 2 : 0) + (x.publisher ? 1 : 0) + (x.isbn ? 1 : 0);
  items = items.map((x, i) => ({ x, i })).sort((a, b) => score(b.x) - score(a.x) || a.i - b.i).map(o => o.x).slice(0, 20);

  await verifyCovers(items);

  res.setHeader('Cache-Control', 'public, s-maxage=86400, stale-while-revalidate=604800');
  res.status(200).json({ ok: true, query: raw, isbn, source, tried, items });
};
