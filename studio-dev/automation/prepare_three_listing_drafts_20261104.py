"""Prepare evidence-grounded copy for the three explicitly selected account-1 products."""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/cyclic30-A1CL1EHU54VFT9-20261104'


def prepare():
    original = json.loads((OUT / 'production-three-before.json').read_text(encoding='utf-8'))
    drafts = {
        'B0HQ6T361R': {
            'name': '绒感V领四扣针织开衫',
            'title': "Women's Fuzzy Knit Cardigan with V-Neck and Button Front",
            'highlights': 'Long sleeves, four front buttons and ribbed edges',
            'bullets': [
                'V-Neck Front: The V-shaped neckline leaves an open frame around your top, with a ribbed border that continues down the button placket.',
                'Four-Button Design: A row of four visible front buttons defines the cardigan. Wear the front open over a top or fasten the buttons for a different look.',
                'Fuzzy Knit Appearance: The knit has a visibly textured surface, adding detail to the solid-color design without a printed pattern.',
                'Long Sleeves and Ribbed Edges: Long sleeves end in ribbed cuffs, with matching ribbing along the hem to frame the shape of the cardigan.',
                'Choose Your Variation: Select the color and size in the variation menu for this women\'s knit cardigan. Tops, shorts and other items shown in styling photos are not part of the cardigan.',
            ],
            'description': "Build a layered look around this women's V-neck cardigan. Its fuzzy-looking knit surface, four-button front and ribbed trim give the solid-color design its character. Long sleeves and ribbed cuffs complete the silhouette. Wear it open over a top to show the neckline, or fasten the front buttons. Choose your preferred color and size from the variation options. This listing is for the cardigan; other clothing and accessories shown in styling photos are not included.",
            'terms': 'womens fuzzy knit cardigan v neck button front long sleeve textured sweater ribbed cuffs layering top',
            'translations': {
                'title': '女士绒感针织开衫，V领纽扣前襟',
                'highlights': '长袖、前襟四颗纽扣及罗纹包边',
                'bullets': 'V领前襟：V形领口搭配罗纹边，包边沿纽扣门襟向下延伸。\n四扣设计：前襟可见四颗纽扣，可敞开叠搭上衣，也可扣合穿着。\n绒感针织外观：针织表面有可见纹理，为纯色款式增添细节。\n长袖与罗纹边：长袖以罗纹袖口收尾，下摆同样采用罗纹边。\n选择变体：请在变体菜单选择颜色和尺码。造型图中的上衣、短裤及其他单品不属于本开衫。',
                'description': '这款女士V领开衫采用绒感外观针织表面、四扣前襟和罗纹边。长袖配罗纹袖口，可敞开叠搭上衣或扣合前襟。请从变体选项选择颜色及尺码。本商品为开衫，造型图中的其他服饰及配件不包含在内。',
                'terms': '女士 绒感 针织 开衫 V领 纽扣前襟 长袖 纹理 毛衣 罗纹袖口 叠搭 上衣',
            },
            'facts': '已查看供应商原图与Amazon参考图：V领、前襟四扣、长袖、罗纹边、绒感外观。未确认口袋，不采用旧名称“双口袋”。',
            'warnings': '纤维组成、服装实测尺寸、手感及保暖性能未核实，不写对应承诺。供应商主图有AI生成标记，仅作待核对参考，不能据此证明实物细节或抹除标记作为原图发布。',
            'phrases': [('fuzzy','绒感'),('button down','纽扣前襟'),('knit','针织'),('long sleeve','长袖'),('cardigan sweaters','开衫毛衣')],
        },
        'B0HPSZWBCT': {
            'name': '丝绒堆堆领斜扣不对称下摆上衣',
            'title': "Women's Velvet-Look Cowl Neck Top with Asymmetrical Hem",
            'highlights': 'Long sleeves, draped neckline and offset button detailing',
            'bullets': [
                'Draped Cowl Neck: Folds around the neckline create the distinctive cowl-neck shape, making the collar a focal point of this women\'s top.',
                'Offset Button Detail: A visible line of buttons sits to one side of the front, following the angled arrangement of the draped fabric.',
                'Asymmetrical Hem: The uneven hem gives the top a pointed, draped outline. Pair it with simple bottoms to keep the front shape in view.',
                'Velvet-Look Surface: The fabric has a visibly lustrous appearance, with light catching the folds and showing the texture of the selected color.',
                'Long-Sleeve Style: Full-length sleeves complete the silhouette. Choose a color and size from the variation menu; bottoms and accessories in styling photos are not included.',
            ],
            'description': "A draped neckline and asymmetrical hem define this women's long-sleeve top. The offset button detail follows the front drape, while the velvet-look surface catches the light across the folds. Keep the outline in focus with simple bottoms, or wear the top as the central piece of your outfit. Choose the color and size you want in the variation menu. This listing is for the top; other clothing and accessories shown in styling photos are not included.",
            'terms': 'womens velvet look cowl neck draped top asymmetrical hem button detail long sleeve lustrous blouse',
            'translations': {
                'title': '女士丝绒外观堆堆领上衣，不对称下摆',
                'highlights': '长袖、垂坠领口与侧偏纽扣装饰',
                'bullets': '垂坠堆堆领：领口褶皱形成鲜明的堆堆领造型。\n侧偏纽扣细节：前方一侧的可见纽扣沿斜向垂褶排列。\n不对称下摆：不齐下摆呈尖角垂坠轮廓，可搭配简洁下装突出造型。\n丝绒外观表面：表面有可见光泽，光线随褶皱变化显示所选颜色的纹理。\n长袖款式：长袖完成整体轮廓。请在变体菜单选择颜色及尺码；造型图中的下装及配件不包含在内。',
                'description': '这款女士长袖上衣以垂坠领口、不对称下摆和侧偏纽扣细节呈现造型，丝绒外观表面随褶皱反射光线。可搭配简洁下装突出轮廓。请在变体菜单选择颜色和尺码。本商品为上衣，不包含造型图中的其他服饰及配件。',
                'terms': '女士 丝绒外观 堆堆领 垂坠 上衣 不对称下摆 纽扣细节 长袖 光泽 女衫',
            },
            'facts': '已查看供应商缩略图及Amazon研究图：垂坠高领、侧偏纽扣、长袖、尖角不对称下摆、光泽表面；具体纤维组成不采用竞品描述。',
            'warnings': '供应商聚酯纤维/绵羊皮字段冲突，不写组成百分比、真皮或明确纤维配比。现有供应商图片多为80像素缩略图，需原图后才能作图核对。',
            'phrases': [('velvet','丝绒'),('high neck','高领'),('long sleeve','长袖'),('button detail','纽扣细节'),('asymmetrical hem top','不对称下摆上衣')],
        },
        'B0HNP3KW79': {
            'name': '连帽菱格纽扣针织开衫',
            'title': "Women's Hooded Argyle Knit Cardigan with Button Front",
            'highlights': 'Diamond pattern, hood drawstrings, long sleeves and ribbed trim',
            'bullets': [
                'Argyle Pattern: Contrasting diamond shapes run across the knit, giving this women\'s cardigan its distinctive argyle design.',
                'Hooded Neckline: The attached hood and visible drawstrings frame the neckline, adding a hooded finish to the button-front sweater.',
                'Button-Front Styling: A row of front buttons lets you wear the cardigan open over a top or fasten the front to show the patterned knit.',
                'Long Sleeves with Ribbed Trim: Ribbing finishes the sleeve cuffs and lower edge, creating a defined border around the patterned body.',
                'Select Color and Size: Choose the variation you want from the menu. This listing is for the cardigan; pants, jewelry and other styling items shown in photos are not included.',
            ],
            'description': "Bring a contrasting diamond pattern to your outfit with this women's hooded argyle cardigan. The attached hood has visible drawstrings, and the button front offers open or fastened styling. Long sleeves, ribbed cuffs and a ribbed lower edge complete the knit design. Choose your color and size from the available variation options. The cardigan is the item offered; other clothing and accessories in styling photos are not included.",
            'terms': 'womens hooded argyle cardigan diamond pattern knit button front long sleeve ribbed cuffs sweater drawstring',
            'translations': {
                'title': '女士连帽菱格针织开衫，纽扣前襟',
                'highlights': '菱格图案、帽绳、长袖与罗纹边',
                'bullets': '菱格图案：对比色菱形在针织表面形成鲜明菱格设计。\n连帽领口：连帽及可见帽绳勾勒领口，为纽扣开衫增添连帽造型。\n纽扣前襟：一排前襟纽扣，可敞开叠搭上衣或扣合展示图案。\n长袖与罗纹边：袖口及下摆以罗纹收边，为图案衣身形成边框。\n选择颜色和尺码：请从菜单选择变体。本商品为开衫，不包含图片中的裤装、首饰及其他造型用品。',
                'description': '这款女士连帽开衫以对比色菱格图案为特色，帽子带可见帽绳，纽扣前襟可敞开或扣合。长袖、罗纹袖口与下摆完成针织造型。请从变体选项选择颜色及尺码。本商品为开衫，造型图中的其他服饰及配件不包含在内。',
                'terms': '女士 连帽 菱格 开衫 菱形图案 针织 纽扣前襟 长袖 罗纹袖口 毛衣 帽绳',
            },
            'facts': '已查看供应商绿色主图：连帽帽绳、对比色菱格、纽扣前襟、长袖、罗纹边。',
            'warnings': '不采用竞品Polyester-blend或机洗承诺；未作手感、保暖、净重或服装尺寸推断。',
            'phrases': [('argyle','菱格'),('hooded cardigan sweater','连帽开衫毛衣'),('plaid','格纹'),('button down','纽扣前襟'),('knit','针织'),('long sleeve','长袖')],
        },
    }
    patches = []
    for p in original['state']['products']:
        asin = p['sourceImport']['asin']
        draft = drafts[asin]
        competitors = p['competitorResearch']['US']['rankedCompetitors']
        sources = [{'asin':c['asin'], 'url':c['url'], 'title':c['title'], 'bullets':'',
                    'description':'', 'status':'ok', 'source':'observed_amazon_search_title',
                    'checkedAt':c['checkedAt'], 'limitations':['仅采集标题，未读取竞品完整五点、描述、评论或关键词流量。']} for c in competitors]
        keywords = []
        for phrase, translation in draft['phrases']:
            hits = [c['asin'] for c in competitors if phrase.lower() in c['title'].lower()]
            if not hits:
                continue
            keywords.append({'phrase':phrase,'translation':translation,'type':'attribute',
                'sourceAsins':hits,'placement':'title' if not keywords else 'bullets',
                'selected':True,'reason':'来自已采集竞品标题；与可见本品特征核对后采用，未知搜索量。'})
        copy = {k:draft[k] for k in ('title','highlights','description','terms','translations')}
        copy.update(bullets='\n'.join(draft['bullets']), zh='',
            warnings=draft['warnings']+'\n仅使用已观察竞品标题提取的词，未虚构搜索量、购买率或评论。全部变体尚未完成刊登价格和货源覆盖核对。',
            generationEngine={'name':'Codex evidence-grounded draft','version':1},
            productionEvidence={'accountId':1,'reviewerType':'agent','status':'draft_unapproved',
                'createdAt':datetime.now(timezone.utc).isoformat(),'facts':draft['facts'],
                'sourceFiles':['production-three-before.json','collected-images-download-receipts.json',
                    'detail-'+asin+'.json'],'keywordSource':'observed competitor titles; no volume or review claims'})
        assert len(copy['title']) <= 75 and len(copy['highlights']) <= 125
        assert len(copy['bullets'].splitlines()) == 5 and max(map(len,copy['bullets'].splitlines())) <= 500
        assert len(copy['description']) <= 2000 and len(copy['terms'].encode()) <= 249
        patches.append({'id':p['id'],'name':draft['name'],'copy':copy,'research':{
            'sources':sources,'keywords':keywords,
            'structure':'仅观察标题中的款式、领型、袖长及闭合结构表达；未读取完整五点、描述或评论，不推断其策略。',
            'warnings':'标题提词已完成；搜索量、购买率、关键词反查和评论尚未采集。部分ASIN为同父体变体，不按独立需求累加。'}})
    destination = OUT / 'production-three-listing-drafts.json'
    destination.write_text(json.dumps({'accountId':1,'products':patches},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'path':str(destination),'products':[{'id':x['id'],'title':x['copy']['title'],
        'keywords':len(x['research']['keywords']),'termsBytes':len(x['copy']['terms'].encode())} for x in patches]},ensure_ascii=False))


if __name__ == '__main__':
    prepare()
