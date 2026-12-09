// Public browser access is limited to reading and adding secondary workshop submissions.
const wallApi = (() => {
  const endpoint = 'https://vdeiwjuyrgvkvpskilob.supabase.co/rest/v1/secondary_works';
  const apikey = 'sb_publishable_-y7Y1hzsJMJP2XTlMuTNwA_w7pLdwDT';
  async function request(query, row) {
    const options = {headers: {apikey}};
    if (row) {
      options.method = 'POST';
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(row);
    }
    const response = await fetch(endpoint + query, options);
    if (response.ok) return row ? null : response.json();
    const error = await response.json().catch(() => ({}));
    // A retry with the same submission ID may already have succeeded.
    if (row && error.code === '23505') return null;
    throw new Error('未能連接作品牆，請稍後再試。');
  }
  return {
    submit: row => request('', row),
    list: () => request('?select=id,name,title,link,has_html,created_at&order=created_at.desc,id.desc'),
    async html(id) {
      const rows = await request('?select=html&id=eq.' + encodeURIComponent(id));
      if (!rows.length) throw new Error('搵唔到呢份作品。');
      return rows[0].html;
    }
  };
})();
