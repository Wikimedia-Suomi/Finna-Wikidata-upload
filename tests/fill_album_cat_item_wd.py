# Script adds missing items to album category related item in wikidata.
#
# Usage:
# 
#
# 

import re
import sys
import pywikibot
from requests import get
import json

import urllib
import urllib.request
import urllib.parse


def getitembyqcode(repo, itemqcode):
    if (itemqcode == None or itemqcode == ""):
        print("no qcode for item")
        return None

    item = pywikibot.ItemPage(repo, itemqcode)
    if (item.isRedirectPage() == True):
        return None
    return item

def isDisambiguation(item):

    instance_of = item.claims.get('P31', [])
    for claim in instance_of:
        
        if (claim.getTarget().id == 'Q4167410'):
            #print("target is disambiguation page")
            return True
        
    return False

def isHumanItem(item):
    isHuman = False
    instance_of = item.claims.get('P31', [])
    for claim in instance_of:
        
        # family name
        if (claim.getTarget().id == 'Q5'):
            print("instance human ok", claim.getTarget().id)
            isHuman = True
    return isHuman

def isArtistItem(item):
    instance_of = item.claims.get('P31', [])
    for claim in instance_of:
        
        qid = claim.getTarget().id

        # human
        if (qid == 'Q5'):
            return True
        # band
        if (qid == 'Q215380'):
            return True
        # metal band metalliyhtye (Q56816954)
        if (qid == 'Q56816954'):
            return True
        # rockyhtye (Q5741069)
        if (qid == 'Q5741069'):
            return True
        # popyhtye (Q2491498)
        if (qid == 'Q2491498'):
            return True
        # jazzyhtye (Q1684430)
        if (qid == 'Q1684430'):
            return True
        
        #muusikkoduo (Q9212979)
        if (qid == 'Q9212979'):
            return True
        # kansanmusiikkiyhtye (Q113292621)
        if (qid == 'Q113292621'):
            return True

        # musiikkikollektiivi (Q6942541)
        if (qid == 'Q6942541'):
            return True
        
        #virtuaaliyhtye (Q3736859)
        if (qid == 'Q3736859'):
            return True
        
        # black metal -yhtye (Q106581115)
        # subcategory of Q56816954
        if (qid == 'Q106581115'):
            return True
        
    return False

def isCategory(item):
    isCat = False
    instance_of = item.claims.get('P31', [])
    for claim in instance_of:
        qid = claim.getTarget().id

        # might have combinations of last name and disambiguation
        if (claim.getTarget().id == 'Q4167410'):
            print("disambiguation page")
            return False # skip for now

        #Wikimedia-luokka (Q4167836)
        if (qid == 'Q4167836'):
            print("instance ok", qid)
            isCat = True
            
    return isCat


def add_item_link(repo, prop, qcode):
    claim = pywikibot.Claim(repo, prop)
    target = pywikibot.ItemPage(repo, qcode) 
    claim.setTarget(target)
    return claim

def add_item_value(repo, prop, value):
    claim = pywikibot.Claim(repo, prop)
    claim.setTarget(value)
    return claim

def add_item_qualifier(repo, qprop, qtarget):

    q_claim = pywikibot.Claim(repo, qprop, is_reference=False, is_qualifier=True)
    q_claim.setTarget(qtarget)
    return q_claim


def addProperties(repo, artistitem, artistqcode, catitem):

    # instance of
    if not 'P31' in catitem.claims:
        
        # Wikimedia-luokka (Q4167836)
        print("Adding claim: instance of ")
        claim = pywikibot.Claim(repo, 'P31')
        target = pywikibot.ItemPage(repo, 'Q4167836')
        claim.setTarget(target)
        catitem.addClaim(claim)#, summary='Adding 1 claim')

    
    # luokka sisältää (P4224)
    if not 'P4224' in catitem.claims:
        print("Adding claim: contains")
        #claim = pywikibot.Claim(repo, 'P4224')
        #propalbum = pywikibot.ItemPage(repo, 'Q482994') 
        #contclaim.setTarget(propalbum)
        
        # musiikkialbumi (Q482994)
        contclaim = add_item_link(repo, 'P4224', 'Q482994')
        
        #esittäjä (P175)
        presclaim = add_item_qualifier(repo, 'P175', artistitem)
        contclaim.addQualifier(presclaim)
        
        catitem.addClaim(contclaim)#, summary='Adding 1 claim')

        print("Added claim: contains")

    # luokka yhdistää aiheet (P971)
    if not 'P971' in catitem.claims:
        print("Adding claim: combines")
        
        # tämän artistin albumi (Q29035150) (fixed)
        combclaim = add_item_link(repo, 'P971', 'Q29035150')
        catitem.addClaim(combclaim)#, summary='Adding 1 claim')

        combclaimartist = add_item_link(repo, 'P971', artistqcode)
        catitem.addClaim(combclaimartist)#, summary='Adding 1 claim')

        print("Added claim: combines")

def get_existing_page_id(site, title):

    # note: what to do with redirect page?
    # 
    try:
        # What happens if page does not exist yet?
        page = pywikibot.Page(site, title)
        
        # is None returned?
        if (page != None):
            # might throw exception if page does not exist in wikidata?
            pageqid = page.data_item().getID() 
            print("DEBUG: Page " + page.title() + " has id: ", pageqid)
            return pageqid
    except:
        # throws if page is not linked to wikidata yet
        # -> must add item and link to it
        print("Failed opening page: ", title ,".")
        return None
        

    if (page == None):
        print("Could not open page: ", title ,".")

    return None


def fillcategory(artistqcode, catname, lang='fi'):

    site = pywikibot.Site(lang, "wikipedia")
    site.login()

    wdsite = pywikibot.Site('wikidata', 'wikidata')
    wdsite.login()

    repo = wdsite.data_repository()
    
    artistitem = pywikibot.ItemPage(repo, artistqcode)
    dictionary = artistitem.get()

    if (isDisambiguation(artistitem) == True):
        print("disambiguation", artistqcode)
        return False
    
    # check as human or band
    if (isHumanItem(artistitem) == False and isArtistItem(artistitem) == False):
        print("not suitable artist", artistqcode)
        return False
    
    catqid = get_existing_page_id(site, catname)
    if (catqid == None):
        print("no qid for category", catname)

        # TODO:
        # check if there is no wikidata item yet
        # and add if it does not
        #add_artistalbumcat_api(repo, labels, artistitem, artistqcode)

        print('preparing claims...')

        # TODO: check if target exists,
        # use edit (append missing) method if so

        # labels for item
        labels = get_labels_for_item(catname, lang)
        
        #json_data = create_claims(wdsite, final)
        json_claims = create_add_claims(repo, artistitem, artistqcode)

        # TODO: add sitelink as well?
        # sitelinks : fiwki : cat ??

        json_data = {
            'labels': labels,
            #'descriptions': descdata,
            "sitelinks": makesitelinkjson(catname, lang),
            'claims': json_claims
        }

        print('preparing edit...')

        # + summary ?
        add_mediaitem_payload(wdsite, json_data)

        # can we use just combination of site+link or do we need to get qcode for this?
        # or could we combine this to earlier parts?
        #edit_set_sitelink(wdsite, catqid, catname)
        
        print('all done')
        
        return True

    # name of category? -> look for qcode
    catitem = pywikibot.ItemPage(repo, catqid)
    dictionary = catitem.get()
    
    if (isDisambiguation(catitem) == True):
        print("disambiguation", catqid)
        return False
    
    isCat = isCategory(catitem)
    if (isCat == False):
        print("not a category", catqid)
        return False

    # skip for now in case of bug..
    #addProperties(repo, artistitem, artistqcode, catitem)

    json_claims = create_edit_claims(repo, catitem, artistitem, artistqcode)

    # TODO: determine if we need to write (some?) labels ?
    # check if sitelink is missing?

    json_data = {
        #'labels': labels, # can we skip labels in this case?
        #'descriptions': descdata,
        'claims': json_claims
    }

    print('preparing edit...')

    # + summary ?
    # give qid for editing existing item?
    edit_mediaitem_payload(wdsite, catqid, json_data)

    # set sitelink if does not exist ?
    # note: verify it is not yet existing so we don't overwrite by mistake
    #catitem.setSitelink(catname)

    return True



# used when batching claims
def get_labels_for_item(labelname, lang='fi'):
    
    labels = {}

    # category per language..
    
    #labels['mul'] = {'language': 'mul', 'value': labelname}
    labels['fi'] = {'language': 'fi', 'value': labelname} # Luokka:
    #labels['en'] = {'language': 'en', 'value': labelname} # Category:

    return labels

# not in use
def get_description_for_item(lang='fi'):
    
    labels = {}

    # category per language..
    
    labels['fi'] = {'language': 'fi', 'value': 'Wikimedia-luokka'}
    

    return labels

# used when batching claims
def create_claim_item(site, prop, qid):
    claim = pywikibot.Claim(site, prop)
    claim_target = pywikibot.ItemPage(site, qid)
    claim.setTarget(claim_target)

    return claim

# used when batching claims
def create_claim_value(site, prop, value):
    claim_target = value
    claim = pywikibot.Claim(site, prop)
    claim.setTarget(claim_target)

    return claim

def create_claim_qualifier(site, qprop, qtarget):

    q_claim = pywikibot.Claim(site, qprop, is_reference=False, is_qualifier=True)
    q_claim.setTarget(qtarget)
    return q_claim


# TODO: batching while making edits to existing:
# don't overwrite, only add missing claims
def create_edit_claims(site, catitem, artistitem, artistqcode):

    claimlist = []
    
    # TODO: in this case we need to read the item first..
    
    # wikimedia luokka
    if not 'P31' in catitem.claims:
        claim = create_claim_item(site, 'P31', 'Q4167836')
        claimlist.append(claim)
    
    if not 'P4224' in catitem.claims:
        # luokka sisältää (P4224)
        # musiikkialbumi (Q482994)
        contclaim = create_claim_item(site, 'P4224', 'Q482994')
        
        #esittäjä (P175)
        presclaim = create_claim_qualifier(site, 'P175', artistitem)
        contclaim.addQualifier(presclaim)
        claimlist.append(contclaim)

    if not 'P971' in catitem.claims:
        # luokka yhdistää aiheet (P971)
        # tämän artistin albumi (Q29035150) (fixed)
        combclaim = create_claim_item(site, 'P971', 'Q29035150')
        claimlist.append(combclaim)

        combclaimartist = create_claim_item(site, 'P971', artistqcode)
        claimlist.append(combclaimartist)

    json_claims = []
    for claim in claimlist:
        if claim:
            claim = claim.toJSON()
            json_claims.append(claim)

    return json_claims


# used to make batch of claims
def create_add_claims(site, artistitem, artistqcode):

    claimlist = []
    
    # wikimedia luokka
    claim = create_claim_item(site, 'P31', 'Q4167836')
    claimlist.append(claim)
    
    # luokka sisältää (P4224)
    # musiikkialbumi (Q482994)
    contclaim = create_claim_item(site, 'P4224', 'Q482994')
    
    #esittäjä (P175)
    presclaim = create_claim_qualifier(site, 'P175', artistitem)
    contclaim.addQualifier(presclaim)
    claimlist.append(contclaim)

    # luokka yhdistää aiheet (P971)
    # tämän artistin albumi (Q29035150) (fixed)
    combclaim = create_claim_item(site, 'P971', 'Q29035150')
    claimlist.append(combclaim)

    combclaimartist = create_claim_item(site, 'P971', artistqcode)
    claimlist.append(combclaimartist)

    json_claims = []
    for claim in claimlist:
        if claim:
            claim = claim.toJSON()
            json_claims.append(claim)

    return json_claims
    

#def get_token():
    # action=query&meta=tokens

# "sitelinks": 
def makesitelinkjson(catname, lang='fi'):
    return { "fiwiki": { "site": "fiwiki", "title": catname } }
    #return { lang + "wiki": { "site": lang + "wiki", "title": catname } }
    

# TODO: can we use this in wikidata?
# Edit Wikimedia Commons mediaitem using wbeditentity
#def edit_mediaitem(site, page_title, data):
def add_mediaitem_payload(site, data):
    
    # Reload file_page to be sure that we have updated page_id

    #file_page = pywikibot.FilePage(site, page_title)
    #media_identifier = 'M' + str(file_page.pageid) # what is in pageid on error?
    #print("media identifier: ", media_identifier)

    # site: wikidatawiki ?
    # summary: ?

    csrf_token = site.tokens['csrf']
    payload = {
        'action': 'wbeditentity',
        'format': u'json',
        'new': 'item',
        #'id': media_identifier, # not applicable for wikidata?
        #'site': wikidatawiki, # wikidatawiki is not defined
        #'summary': 'creating new item', #+ final.labelname,
        'data':  json.dumps(data),
        'token': csrf_token,
        #'lag': 5, # 5 seconds is default
        #'bot': False,  # in case you're using a bot account (which you should)
        'bot': True,  # in case you're using a bot account (which you should)
    }
    print(payload)
    
    request = site.simple_request(**payload)
    ret = request.submit()
    return ret

def edit_mediaitem_payload(site, mid, data):
    
    # Reload file_page to be sure that we have updated page_id

    #file_page = pywikibot.FilePage(site, page_title)
    #media_identifier = 'M' + str(file_page.pageid) # what is in pageid on error?
    #print("media identifier: ", media_identifier)

    # site: wikidatawiki ?
    # summary: ?

    csrf_token = site.tokens['csrf']
    payload = {
        'action': 'wbeditentity',
        'format': u'json',
        #'new': 'item', # not new?
        'id': mid, # qcode
        #'site': wikidatawiki, # wikidatawiki is not defined
        #'summary': 'creating new item', #+ final.labelname,
        'data':  json.dumps(data),
        'token': csrf_token,
        #'lag': 5, # 5 seconds is default
        #'bot': False,  # in case you're using a bot account (which you should)
        'bot': True,  # in case you're using a bot account (which you should)
    }
    print(payload)
    
    request = site.simple_request(**payload)
    ret = request.submit()
    return ret

def edit_set_sitelink(site, mid, title):
    csrf_token = site.tokens['csrf']
    payload = {
        'action': 'wbsetsitelink',
        'format': u'json',
        'id': mid, # is this qcode? not needed if using site and link?
        'site': 'fiwiki', # wikisite where page is
        'linksite': 'fiwiki', # wikisite where page is
        'title': title, # name of page
        'linktitle': title, # name of page, if empty page is removed?
        #'summary': 'creating new item', #+ final.labelname,
        'token': csrf_token,
        #'lag': 5, # 5 seconds is default
        #'bot': False,  # in case you're using a bot account (which you should)
        'bot': True,  # in case you're using a bot account (which you should)
    }
    print(payload)
    
    request = site.simple_request(**payload)
    ret = request.submit()
    return ret


# main()

if __name__ == "__main__":
    
    lang = 'fi'
    
    if len(sys.argv) < 3:
        print("Script needs artist and category.")  # noqa
        print('Usage: script <artistqcode> "<cat name>" ')  # noqa
        exit(1)
        
    # needs artist
    expectedartist = sys.argv[1]
    print(f"Expected artist from parameter: {expectedartist}")

    expectedcat = sys.argv[2]
    print(f"Expected category from parameter: {expectedcat}")

    # for now, both should be qcodes
    fillcategory(expectedartist, expectedcat, lang)

    print("done.")

