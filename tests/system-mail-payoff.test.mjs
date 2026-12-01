import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {stripTypeScriptTypes} from 'node:module';
import vm from 'node:vm';
import {withMailPayoff} from '../supabase/functions/_shared/mail-payoff.mjs';

test('mail branding changes only available body formats, preserving destinations, links, attachments and idempotency',()=>{
 const payload={sender:{email:'sender@example.invalid'},to:[{email:'customer@example.invalid'}],cc:[{email:'contact@example.invalid'}],bcc:[{email:'internal@example.invalid'}],replyTo:{email:'reply@example.invalid'},subject:'Uw offerte',headers:{idempotencyKey:'fixed-key'},attachment:[{name:'voorwaarden.txt',content:'unchanged'}],textContent:'Offerte https://www.roofsignal.nl/offerte#secret',htmlContent:'<html><body><a href="https://www.roofsignal.nl/offerte#secret">Openen</a></body></html>'},before=structuredClone(payload),branded=withMailPayoff(payload);
 assert.deepEqual(payload,before);assert.deepEqual({...branded,textContent:payload.textContent,htmlContent:payload.htmlContent},payload);
 assert.equal(branded.textContent,payload.textContent+'\n\nRoofSignal · Property Intelligence');assert.ok(branded.htmlContent.indexOf('data-roofsignal-payoff')<branded.htmlContent.indexOf('</body>'));
 assert.ok(branded.htmlContent.includes('<a href="https://www.roofsignal.nl/offerte#secret">Openen</a>'));assert.deepEqual(withMailPayoff(branded),branded);
});
test('Brevo and Resend formats both get the payoff, with no unsolicited format or metadata',()=>{
 for(const field of ['textContent','text','htmlContent','html']){
  const result=withMailPayoff({[field]:'Body'});assert.deepEqual(Object.keys(result),[field]);assert.match(result[field],/Property Intelligence/);assert.deepEqual(withMailPayoff(result),result);
 }
 assert.deepEqual(withMailPayoff({subject:'Only metadata'}),{subject:'Only metadata'});
});
async function builder(path,start,end,name){
 const source=await readFile(new URL('../supabase/functions/'+path,import.meta.url),'utf8'),code=source.slice(source.indexOf(start),source.indexOf(end)),context={withMailPayoff,escapeHtml:v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')};
 vm.runInNewContext(stripTypeScriptTypes(code)+';globalThis.build='+name,context);return context.build;
}
test('actual invitation, customer and employee login/reset templates preserve their action link and carry the payoff',async()=>{
 const link='https://www.roofsignal.nl/portal-login#private-token';
 const portal=await builder('send-portal-login-link/index.ts','function buildPortalEmail(', 'async function sendEmail(', 'buildPortalEmail');
 for(const mode of ['magiclink','password_reset'])for(const audience of ['customer','employee']){
  const mail=portal(mode,link,audience,'Ferry <test>');assert.match(mail.text,/Property Intelligence/);assert.match(mail.html,/Property Intelligence/);assert.ok(mail.text.includes(link));assert.ok(mail.html.includes('href="'+link+'"'));assert.ok(mail.html.includes('Ferry &lt;test&gt;'));assert.ok(mail.subject.includes('RoofSignal'));
 }
 const activation=await builder('create-portal-customer/index.ts','function buildActivationEmail(', 'async function sendActivationEmail(', 'buildActivationEmail'),mail=activation(link,'VvE Test');
 assert.match(mail.text,/Property Intelligence/);assert.match(mail.html,/Property Intelligence/);assert.ok(mail.html.includes('href="'+link+'"'));assert.match(mail.text,/VvE Test/);
});
