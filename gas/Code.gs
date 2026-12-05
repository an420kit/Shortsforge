function doGet() {
  setup();
  const t = HtmlService.createTemplateFromFile('Index');
  t.apiBase = PropertiesService.getScriptProperties().getProperty('API_BASE_URL') || '';
  return t.evaluate().setTitle('ShortsForge Studio');
}

function config_() {
  const p = PropertiesService.getScriptProperties();
  const base = p.getProperty('API_BASE_URL');
  const key = p.getProperty('APP_API_KEY');
  if (!base || !key) throw new Error('Set API_BASE_URL and APP_API_KEY in Script Properties.');
  return {base: base.replace(/\/$/, ''), key: key};
}

function api_(path, method, body) {
  const c = config_();
  const options = {method: method, contentType: 'application/json',
    headers: {'X-API-Key': c.key}, muteHttpExceptions: true};
  if (body) options.payload = JSON.stringify(body);
  const response = UrlFetchApp.fetch(c.base + path, options);
  const code = response.getResponseCode();
  if (code < 200 || code >= 300) throw new Error('Worker API ' + code + ': ' + response.getContentText());
  return JSON.parse(response.getContentText());
}

function setup() {
  const props = PropertiesService.getScriptProperties();
  let id = props.getProperty('JOB_SHEET_ID');
  if (!id) {
    const ss = SpreadsheetApp.create('ShortsForge Job History');
    id = ss.getId();
    props.setProperty('JOB_SHEET_ID', id);
    const sheet = ss.getActiveSheet();
    sheet.setName('Jobs');
    sheet.appendRow(['Job ID', 'URL', 'Status', 'Created', 'Clip Count', 'Note', 'Error']);
  }
  return id;
}

function saveJob_(job) {
  const ss = SpreadsheetApp.openById(setup());
  const sheet = ss.getSheetByName('Jobs');
  const last = sheet.getLastRow();
  const match = last > 1 ? sheet.getRange(2, 1, last - 1, 1)
    .createTextFinder(job.id).matchEntireCell(true).findNext() : null;
  const row = [job.id, job.url, job.status, new Date(job.created * 1000),
    (job.clips || []).length, job.note || '', job.error || ''];
  if (match) sheet.getRange(match.getRow(), 1, 1, row.length).setValues([row]);
  else sheet.appendRow(row);
}

function submitVideo(url, clips, seconds) {
  const job = api_('/jobs', 'post', {url: url, clips: Number(clips || 3),
    clip_seconds: Number(seconds || 30)});
  saveJob_(job);
  return job;
}

function getJobs() {
  const jobs = api_('/jobs', 'get');
  jobs.forEach(saveJob_);
  return jobs;
}
