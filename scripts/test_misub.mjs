// Run from the repository root with MiSub and js-yaml installed under .ci/.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { parseIniTemplate } from '../.ci/misub/functions/modules/subscription/template-parsers/ini-template-parser.js';
import { applySmartModelOptimizations } from '../.ci/misub/functions/modules/subscription/template-processor.js';
import { renderClashFromTemplateModel } from '../.ci/misub/functions/modules/subscription/template-renderers/render-clash.js';

const yaml = createRequire(new URL('../.ci/test.cjs', import.meta.url))('js-yaml');
const ini = readFileSync('config/Home_Routing.ini', 'utf8');
const samples = ['HK01','台北01','JPv6','SG1','首爾 1','US 2','BUSINESS','UK London',
    '香港-转日本','剩余流量 JP','HK-US 02','JP 香港','🇭🇰 Taiwan','JP 套餐到期'];
const proxies = samples.map(name => ({name, type:'http', server:'127.0.0.1', port:8080}));
const original = parseIniTemplate(ini, {isMeta:true, ruleLevel:'none', proxies});
const names = new Set(original.groups.map(g => g.name));
assert.equal(names.size, original.groups.length, 'Duplicate group name');
for (const group of original.groups) {
    for (const filter of group.filters || []) new RegExp(filter, 'i');
    for (const member of group.members) {
        assert(names.has(member) || ['DIRECT','REJECT'].includes(member), 'Unknown member: ' + member);
    }
}

for (const isChinaClient of [false,true]) {
    const opts = {ruleLevel:'none', isMeta:true, isChinaClient, proxies};
    const model = applySmartModelOptimizations(parseIniTemplate(ini, opts));
    const cfg = yaml.load(renderClashFromTemplateModel(model, {isChinaClient}));
    const groups = new Map(cfg['proxy-groups'].map(g => [g.name,g.proxies]));
    assert.deepEqual(new Set(groups.keys()), names);
    function walk(name, seen = new Set()) {
        if (!groups.has(name)) {
            assert(samples.includes(name) || ['DIRECT','REJECT'].includes(name), name);
            return;
        }
        assert(!seen.has(name), 'Circular group: ' + name);
        const members = groups.get(name);
        assert(members.length, 'Empty group: ' + name);
        for (const child of members) walk(child, new Set(seen).add(name));
    }
    for (const name of names) walk(name);
    assert(groups.has('🌐 DNS 出口'));
    assert.deepEqual(groups.get('🌐 非港自动'), samples.slice(1,6));
    const providers = cfg['rule-providers'];
    const sequence = cfg.rules.map(rule => {
        const [type, value] = rule.split(',');
        assert(groups.has(rule.split(',').at(-1)), rule);
        if (type !== 'RULE-SET') return rule;
        const p = providers[value];
        assert(p && p.url.includes('imauzzc/clash') && p.format === 'text' && p.behavior === 'classical', rule);
        return p.url.split('/').at(-1) + ',' + rule.split(',').at(-1);
    });
    const expected = ini.split(/\r?\n/).filter(s => s.startsWith('ruleset=')).map(line => {
        const [, policy, source] = line.match(/^ruleset=([^,]+),(.+)$/);
        const key = source.startsWith('[]') ? source.slice(2).replace(/^FINAL$/, 'MATCH') : source.split('/').at(-1);
        return key + ',' + policy;
    });
    assert.deepEqual(sequence, expected);
    assert.equal(sequence[5], 'GEOSITE,category-ads-all,🛑 全球拦截');
    let last = -1;
    for (const prefix of ['Block_ULA.list','LocalAreaNetwork.list','GEOSITE,category-ads-all',
        'Private_Space.list','Emby.list','Telegram_APAC.list','Telegram_US.list','Telegram_Other.list',
        'GEOSITE,telegram','AI_Platforms.list','GEOSITE,github','GEOSITE,youtube','GEOSITE,microsoft@cn',
        'GEOSITE,microsoft','GEOSITE,apple-cn','GEOSITE,apple','GEOSITE,cn','GEOSITE,geolocation-!cn',
        'GEOIP,CN','MATCH']) {
        const i = sequence.findIndex(s => s.startsWith(prefix + ','));
        assert(i > last, 'Missing or out of order: ' + prefix);
        last = i;
    }
    console.log({isChinaClient, rules:sequence.length, groups:groups.size, providers:Object.keys(providers).length});
}
