// Browser diagnostics contain fixed event names and safe metadata only.
export function report(event: string, fields: { status?: number; requestId?: string; method?: string; code?: string } = {}) {
  console.error('[capsule]', event, fields);
}

export function requestReference(response: Response) {
  const value = response.headers.get('X-Request-ID');
  return value && /^[a-f0-9]{32}$/.test(value) ? value : undefined;
}

export async function monitoredFetch(url: string, init?: RequestInit) {
  let response: Response;
  try { response = await fetch(url, init); }
  catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error;
    report('api_network_error', {method: init?.method || 'GET'});
    throw new Error('Cannot reach the API. Check the connection and deployment.');
  }
  if (!response.ok) report('api_http_error', {status: response.status, method: init?.method || 'GET', requestId: requestReference(response)});
  return response;
}
