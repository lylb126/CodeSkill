"""V5.1 frozen mock: independent UI/UX acceptance checks, no actual model invocation."""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import json,os
ROOT=Path(__file__).resolve().parent
AXE=os.environ['AXE_SCRIPT']
checks=[]
def test(name,dimension,fn):
    try: detail=fn();checks.append(dict(name=name,dimension=dimension,passed=True,detail=detail))
    except Exception as e: checks.append(dict(name=name,dimension=dimension,passed=False,detail=str(e)[:1000]))
def nav(p,name):p.get_by_role('button',name=name,exact=True).click()
def scenario(p,name):
    t=p.get_by_label('演示场景',exact=True);t.click()
    p.get_by_role('option',name=name,exact=True).click()
    expect(t).to_contain_text(name)
def no_overflow(p):return p.evaluate('document.documentElement.scrollWidth<=innerWidth')
with sync_playwright() as pl:
    b=pl.chromium.launch(headless=True,executable_path=os.environ['CHROMIUM_EXECUTABLE'])
    def fresh(w=1366):
        p=b.new_page(viewport={'width':w,'height':900},reduced_motion='reduce')
        p.set_default_timeout(4000);p.goto((ROOT/'v51.html').as_uri());expect(p.locator('.map-summary')).to_be_visible();return p
    def using(fn,w=1366):
        p=fresh(w)
        try:return fn(p)
        finally:p.close()
    def layout(p,name):
        nav(p,name);assert no_overflow(p),f'{name} horizontal overflow'
        expect(p.get_by_role('button',name=name,exact=True)).to_have_attribute('aria-current','page')
        return "无全页横溢，导航当前项正确"
    for w in (1366,390,320):
        for n in ('现场地图','人员监测','告警记录','设备台账'):
            test(f'{w}px {n} 全页横溢/导航','布局与视觉',lambda w=w,n=n:using(lambda p:layout(p,n),w))
    def data_case(p,scene,expected_rows,txt=None):
        nav(p,'人员监测');scenario(p,scene)
        if expected_rows:expect(p.locator('tbody tr')).to_have_count(expected_rows)
        else:expect(p.locator('tbody tr')).to_have_count(0)
        if txt:expect(p.locator('.work-page')).to_contain_text(txt)
        return f'行数 {expected_rows}; '+str(txt)
    for scene,rows,txt in [('8 人 · 典型',8,'共 8 人'),('0 人 · 无数据',0,'暂无监测对象'),('1 人',1,'共 1 人'),('120 人 · 压力样例',10,'共 120 人'),('数据加载中',0,'状态未知'),('读取失败',0,'不能视为无告警'),('全部离线',8,'离线'),('定位不可用',8,'位置未知'),('最后已知位置',8,'最后已知')]:
        test('人员场景：'+scene,'数据与语义',lambda scene=scene,rows=rows,txt=txt:using(lambda p:data_case(p,scene,rows,txt)))
    def uniform(p):
        nav(p,'人员监测');heights=p.locator('tbody tr').evaluate_all('es=>es.map(e=>e.getBoundingClientRect().height)')
        fields=p.locator('.toolbar .field').evaluate_all('es=>es.map(e=>e.getBoundingClientRect().height)')
        assert heights==[52]*8,heights
        assert fields==[42]*3,fields
        return {'rows':heights,'fields':fields}
    test('桌面同行高及控件高度','布局与视觉',lambda:using(uniform))
    def dropdown(p):
        nav(p,'人员监测');t=p.get_by_label('区域筛选',exact=True);t.click();popup=p.locator('.select-popup');expect(popup).to_be_visible()
        assert popup.evaluate("(e)=>{const s=getComputedStyle(e),r=e.getBoundingClientRect();return s.borderTopWidth==='1px'&&s.borderTopStyle==='solid'&&s.borderTopColor==='rgb(255, 255, 255)'&&r.left>=-1&&r.right<=innerWidth+1&&r.top>=-1&&r.bottom<=innerHeight+1}")
        assert not p.locator('select').count()
        p.keyboard.press('Escape');expect(popup).not_to_be_visible();expect(t).to_be_focused()
        t.press('Enter');expect(popup).to_be_visible();p.wait_for_function("document.querySelector('.select-popup')?.contains(document.activeElement)",timeout=3000)
        p.keyboard.press('ArrowDown');p.wait_for_function("document.querySelector('.select-popup [data-highlighted]')?.textContent?.trim()==='A区'",timeout=3000);p.keyboard.press('Enter');expect(t).to_contain_text('A区')
        return '展开边框、裁切、无 native select、Escape 回焦及键盘选项'
    for w in (1366,390,320):test(f'{w}px 下拉组件','操作与组件',lambda w=w:using(dropdown,w))
    def map_normal(p):
        expect(p.locator('[data-pin]')).to_have_count(7);expect(p.locator('[data-pin="SH-008"]')).to_have_count(0);return '7 当前位置，无离线人员虚假位置'
    test('地图正常/离线无位置','数据与语义',lambda:using(map_normal))
    def map_noloc(p):
        scenario(p,'定位不可用');expect(p.locator('[data-pin]')).to_have_count(0);expect(p.locator('.map-summary')).to_contain_text('8 未知');expect(p.locator('.map-state')).to_contain_text('定位不可用不代表人员不在场');return '0 pin，8 个未知，不作为缺席'
    test('全部位置未知','数据与语义',lambda:using(map_noloc))
    def map_stale(p):
        scenario(p,'最后已知位置');expect(p.locator('[data-pin="SH-008"]')).to_have_class('marker stale');expect(p.locator('[data-pin="SH-008"]')).to_have_attribute('aria-label','徐晨 SH-008 最后已知位置');return '标记和名称明确最后已知'
    test('过期位置独立语义','数据与语义',lambda:using(map_stale))
    def active_sos(p):
        scenario(p,'120 人 · 压力样例');nav(p,'告警记录')
        expect(p.get_by_role('button',name='SOS 2',exact=True)).to_be_visible()
        p.get_by_role('button',name='SOS 2',exact=True).click()
        expect(p.locator('.alarm-rows .alarm-row')).to_have_count(2)
        p.locator('.alarm-rows .alarm-row').first.click();p.get_by_role('button',name='标记已读（演示）',exact=True).click()
        expect(p.get_by_role('button',name='SOS 2',exact=True)).to_be_visible()
        expect(p.locator('.alarm-detail')).to_contain_text('已读');expect(p.locator('.alarm-detail')).to_contain_text('已读不表示事件解除');expect(p.locator('.alarm-rows .alarm-row')).to_have_count(2)
        return '已读后 SOS 仍为 2，并保留事件'
    test('两起 SOS 已读不能解除','关键任务与语义',lambda:using(active_sos))
    def context(p):
        nav(p,'设备台账');q=p.get_by_label('设备搜索',exact=True);q.fill('SH-003')
        expect(p.locator('tbody tr')).to_have_count(1);p.get_by_role('button',name='查看 SH-003 赵峰',exact=True).click()
        p.get_by_role('button',name='查看地图',exact=True).click()
        expect(p.locator('.map-dock')).to_contain_text('赵峰')
        p.get_by_role('button',name='返回原工作台',exact=True).click()
        expect(p.get_by_label('设备搜索',exact=True)).to_have_value('SH-003')
        expect(p.locator('tbody tr')).to_have_count(1)
        return '设备→正确地图对象→返回保留过滤'
    test('跨页设备定位与返回','关键任务与语义',lambda:using(context))
    def search_empty(p):
        nav(p,'人员监测');p.get_by_label('人员搜索',exact=True).fill('zzz-nomatch')
        expect(p.locator('.work-page')).to_contain_text('无匹配结果')
        p.get_by_role('button',name='清除筛选',exact=True).click()
        expect(p.locator('tbody tr')).to_have_count(8);return '无匹配与恢复'
    test('搜索无匹配并恢复','操作与组件',lambda:using(search_empty))
    def page_large(p):
        nav(p,'人员监测');scenario(p,'120 人 · 压力样例')
        p.get_by_role('button',name='下一页',exact=True).click();expect(p.locator('.pagination')).to_contain_text('11–20 / 120 条')
        p.get_by_label('人员搜索',exact=True).fill('Test-120');expect(p.locator('tbody tr')).to_have_count(1)
        expect(p.locator('tbody tr')).to_contain_text('Test-120');return '分页与长文本查找'
    test('120 条分页与搜索','操作与组件',lambda:using(page_large))
    def ax(p,name):
        nav(p,name);p.add_script_tag(path=AXE)
        d=p.evaluate("async()=>await axe.run(document,{runOnly:{type:'rule',values:['button-name','label','aria-allowed-attr','aria-valid-attr','landmark-one-main','color-contrast']}})")
        v=[{'id':x['id'],'nodes':[{'target':y['target'],'summary':y['failureSummary']} for y in x['nodes']]} for x in d['violations']]
        incomplete=[{'id':x['id'],'count':len(x['nodes'])} for x in d['incomplete']]
        assert not v,json.dumps({'violations':v,'incomplete':incomplete},ensure_ascii=False)
        return {'violations':v,'incomplete':incomplete}
    for n in ('现场地图','人员监测','告警记录','设备台账'):test(n+' axe 6 项规则','无障碍选定规则',lambda n=n:using(lambda p:ax(p,n)))
    b.close()
print(json.dumps(checks,ensure_ascii=False,indent=2))
