# Script creates wikidata item for a music publishing label.
#
# Usage:
# python3 
#
# 

import re
import sys
import pywikibot
from pywikibot.data import sparql
from pywikibot.data.sparql import SparqlQuery

import json
#import psycopg2
#import sqlite3

import requests

import urllib
import urllib.request
import urllib.parse

import xml.etree.ElementTree as XEltree

def endswith(text, char):
    if (len(text) < 1):
        return False
    ch = text[len(text)-1]
    if (ch == char):
        return True
    return False

def removelastchar(text):
    if (len(text) > 0):
        return text[:len(text)-1]
    return text

def endswithcommaordot(text):
    if (len(text) < 1):
        return False
    ch = text[len(text)-1]
    if (ch == ","):
        return True
    if (ch == "."):
        return True
    return False

def isinbrackets(text):
    if (text[0] == '[' and text[len(text)-1] == ']'):
        return True
    return False

# cleanup if string starts and ends with brackets,
# location name might be in brackets
def removefirstlastbracket(text):
    if (text[0] == '[' and text[len(text)-1] == ']'):
        return text[1:len(text)-1]
    
    # otherwise do nothing
    return text

def addtolist(dest, s):
    if (s == None):
        return
    if (len(s) == 0):
        return
    # throw up exception, python does not catch this otherwise
    if (dest == s):
        exit()
    if s in dest:
        return
    dest.append(s)

def additemtolist(dest, item):
    if item in dest:
        return
    dest.append(item)

# cleanup and normalize information to plain list without duplicates
def cleanupaddtolist(dest, source):
    if isinstance(source, list):
        for l in source:
            l = l.strip()
            addtolist(dest, l) 
        
    else:
        source = source.strip()
        addtolist(dest, source) 

# class FinnaRecord


# final parameters to push into wikidata:
# after parsing finna data and finding qcodes
class FinalParams:
    def __init__(self):
        self.languages = list() #dict() # name<-> qcode
        self.location = list()
        self.sourceurl = ""
        self.labelname = "" # record label name to add
        
        self.muslabelqid = None

        self.instancetype = ''

# / class FinalParams


# in case query gives wikidata link instead of plain qcode
# -> parse to plain qcode
def parseqcodefromwikidatalink(text):

    # should have "entity/Q.."
    # should not have "entity/statement/Q.."

    ilast = text.rfind("/", 0, len(text)-1)
    if (ilast < 0):
        return text
    return text[ilast+1:]

# check that qcode seems valid
def isQcode(qcode):
    if (qcode == None):
        return False
    
    # must have at least Q and numbers
    if (len(qcode) < 2):
        return False
    ch = qcode[0]
    if (ch != "Q"):
        return False
    
    # uuid instead of plain qcode?
    if (qcode.find("-") > 0):
        return False

    # does it look like valid integer as well?
    qnum = qcode[1:]
    inum = int(qnum)
    if (inum < 1):
        return False
    return True

def escapesinglequote(s):
    return s.replace("'", "''")


# list qcodes only where it is linking
def getQcodesFromProperty(item, prop):
    qlist = list()
    
    propclaims = item.claims.get(prop, [])
    #propclaims = item.claims[prop]
    for claim in propclaims:
        qid = claim.getTarget().id
        if (qid not in qlist):
            qlist.append(qid)
    return qlist


def isDisambiguation(item):

    instance_of = item.claims.get('P31', [])
    for claim in instance_of:
        
        if (claim.getTarget().id == 'Q4167410'):
            #print("target is disambiguation page")
            return True
        
    return False

def getitembyqcode(repo, itemqcode):
    if (itemqcode == None or itemqcode == ""):
        print("no qcode for item")
        return None
    if (isQcode(itemqcode) == False):
        print("not a valid qcode")
        return None

    item = pywikibot.ItemPage(repo, itemqcode)
    if (item.isRedirectPage() == True):
        return None
    return item

def getlabelbylangfromitem(item, lang):

    for li in item.labels:
        label = item.labels[li]
        if (li == lang):
            # check if label is 'none' ?
            print("DEBUG: found label for ", item.getID() ," in lang ", lang ,": ", label)
            return label
    return None

def getlabelbyanylangfromitem(item, langs):

    for li in item.labels:
        label = item.labels[li]
        if li in langs:
            # check if label is 'none' ?
            print("DEBUG: found label for ", item.getID() ," in lang ", li ,": ", label)
            return label
    return None

def getaliasesbylangfromitem(item, lang):

    # note: this can have multiple values, not just one like normal label
    for li in item.aliases:
        alabels = item.aliases[li]
        if (li == lang):
            #print("DEBUG: found label alias for ", item.getID() ," in lang ", lang ,": ", label)
            return alabels
    return None

# get labels (names) of entities in given property of given item
def getlabelofpropbylangfromitem(repo, item, prop, lang):

    qlist = list()
    
    propclaims = item.claims.get(prop, [])
    for claim in propclaims:
        qid = claim.getTarget().id
        propitem = getitembyqcode(repo, qid)
        if (propitem != None):
            lbls = getlabelbylangfromitem(propitem, lang)
            if (lbls != None):
                for l in lbls:
                    addtolist(qlist, qlist)
    return qlist

def isItemInstanceOf(item, qcode):

    if (qcode == None or qcode == ""):
        print("no qcode for instance")
        return False

    instance_of = item.claims.get('P31', [])
    for claim in instance_of:
        qid = claim.getTarget().id
        if (qid == qcode):
            print("ok, matching instance found")
            return True
        print("item is instance of: ", qid)
        
    print("item is not instance of:", qcode)
    return False

#def runSparqlQuery(repo, query):

def makeSparqlQuery(text, withabout=False, withschema=True, searchaltlabel=False, lang='fi', instanceof=None):

    # TODO: filter by instance of music style etc. in query, 
    # needs both property and qcodes..
    
    # this query might work for partial labels..
    #query = 'SELECT ?item ?itemLabel'
    #query += ' WHERE {'
    #query += ' ?item rdfs:label ?itemLabel.'
    #query += ' FILTER(CONTAINS(LCASE(?itemLabel), "' + genre + '"@' + lang +')).'
    #query += ' } limit 10'

    # TODO: also add instance of in results to simiplify further parsing?

    #query = 'SELECT distinct ?item ?itemLabel ?itemDescription WHERE {'
    query = ''
    if (searchaltlabel == False):
        query = 'SELECT distinct ?item ?itemLabel WHERE {'
        query += ' ?item ?label "'+ text +'"@' + lang + '.' 
    else:
        query = 'SELECT distinct ?item ?itemLabel ?itemAltLabel WHERE {'
        query += ' ?item ?altLabel "'+ text +'"@' + lang + '.' 

    # limit by instance whenever possible:
    # sometimes there are too many or unpredictable qcodes to use this..
    if (instanceof != None):
        query += ' ?item wdt:P31 wd:' + instanceof + ' .'

    # else: # return found instance (also add into select-part)
    # if we use this we would get two rows when there's two instances of in item..
    #query += ' ?item wdt:P31 ?instanceOf.'

    if (withabout == True):
        # without this query may timeout or result in error sometimes..
        # but might need to remove this sometimes to get any results,
        # also could be needed to filter out some other odd things..
        query += ' ?article schema:about ?item .' 
    
    if (withschema == True):
        # note: having this schema in query sometimes makes it impossible to find record labels for some reason
        query += ' ?article schema:inLanguage "' + lang + '" .' # note part of below
    
    #query += ' ?article schema:isPartOf <https://' + lang + '.wikipedia.org/>.' # not useful if there is no article in wikipedia?
    query += ' SERVICE wikibase:label { bd:serviceParam wikibase:language "' + lang + '". } }'

    return query

# note that while finna might give items in finnish, also swedish and english are possible..
# and if other sources are queried those might be in english.
# some items in wikidata might not have finnish label, but might have in "mul" or english, or vice versa..
def searchItembySparql(repo, text, withabout=False, withschema=True, searchaltlabel=False, lang='fi', instanceof=None):

    print("DEBUG: searching item with label: ", text)

    endpoint = 'https://query.wikidata.org/sparql'
    entity_url = 'https://www.wikidata.org/entity/' # must be provided when endpoint is given
    
    # TODO: filter by instance of music style etc. in query, 
    # needs both property and qcodes..
    
    query = makeSparqlQuery(text, withabout, withschema, searchaltlabel, lang, instanceof)
    

    print("DEBUG: using endpoint: ", endpoint)

    query_object = sparql.SparqlQuery(endpoint=endpoint, entity_url=entity_url)

    print("DEBUG: executing SPARQL query: ", query)
    
    # Execute the SPARQL query and retrieve the data
    data = query_object.select(query, full_data=True)
    if data is None:
        print("SPARQL failed. query error or login BUG?")
        return None

    # if there are too many other results, might be too ambigious -> cancel?
    print("DEBUG: checking query results.. ")

    # TODO:
    # might have multiple publishers for example,
    # add something like instance of to separate record label and record company (where it might matter)
    # -> store tuple instead of plain qcode?
    qcodes = list()

    # in case of multiple entries and multiple rows, don't check same again
    rejectedqcodes = list()

    accepteditems = list()

    for row in data:
        print("DEBUG: row:", row)
        page_id = str(row['item'])
        
        #page_instance = str(row['instanceOf'])
        
        # error: page_id is a link, not just qcode..
        # Http://www.wikidata.org/entity/Q484179
        # -> strip it
        itemqcode = parseqcodefromwikidatalink(page_id)
        if (isQcode(itemqcode) == False):
            # sometimes there is article url instead of qcode, verify
            print("not a valid qcode: ", itemqcode)
            continue

        print("DEBUG: page id:", page_id , " qcode:", itemqcode)

        # queries can give duplicates if items have multiple instances of
        # or alternative labels (depending on query) -> skip check if we already accepted same qcode
        if itemqcode in qcodes:
            continue
        if itemqcode in rejectedqcodes:
            # already rejected, duplicate row?
            continue
        
        # check: in some cases it is not in wd:qcode format but might have page link
        # like <https://fi.wikipedia.org/wiki/Universal_Music_Group>
        # this can be filtered out with schema:about row, 
        # but we can't locate some wikidata entries if that is applied for some reason..
        # so anyway, double-check regardless of whatever we use and skip if not valid qcode

        # should not give redirects but filter those out if any
        item = getitembyqcode(repo, itemqcode)
        if (item == None):
            # invalid qcode?
            #print("DEBUG: invalid qcode ", itemqcode, " or other error?")
            addtolist(rejectedqcodes, itemqcode)
            continue

        # disambiguation should not be used as targets
        if (isDisambiguation(item) == True):
            #print("DEBUG: item ", page_id, " is for disambiguation only")
            addtolist(rejectedqcodes, itemqcode)
            continue

        page_label = str(row['itemLabel'])
        # check: not in every query
        #page_altlabel = str(row['itemAltLabel'])
        print("DEBUG: id:", page_id, "label:", page_label)
        
        #lbl = getlabelbylangfromitem(item, lang)
        #if (lbl == None):
            # no label in this language?
        #    print("no label in language: ", lang)
        #    continue
        #if (lbl != page_label):
        #    print("WARN: id", page_id, "label", page_label, "differs from item", lbl)
        

        # TODO: comparison this way is bugged: 
        # 'itemLabel': Vallila Music House@fi does not match search Vallila Music House
        # -> strip()/trim() ?
        # also upper/lower-case might not match in some cases

        # TODO: compare with alternate label(s) if there are multiple
        # might have difference in upper/lower case in some cases? (Of, And..)
        #if (lbl != text and lbl.lower() != text.lower()):
        #if (page_label.strip() != text.strip() and searchaltlabel == False):
            # not correct label for some reason
        #    print("label does not match search: ", page_label)
        #    continue

        # we would want to verify item is instance of correct type:
        # query may give anything at any type currently.
        # problem is that there may be many sub-types 
        # so filtering in query by instances might need a long list.
        # another issue is that data can be simply broken for some reason, so avoid using those.

        #print("using qid", itemqcode)
        # avoid duplicates
        addtolist(qcodes, itemqcode)
        
        additemtolist(accepteditems, item)
        
        # should use qcode to name pair directly? map<> alternative?
        # if we fetch more information in same query we can get douple entries
        # due to multiple instances of and such, need to handle those as well.
        # instead, keep the item instance itself?
        #addtolist(qcodes, tuple((itemqcode, page_label)))

    if (len(accepteditems) == 0):
        print("did not find item for:", text)
    return accepteditems


# search by value in property instead of text in label:
# should be string or integer without language specific label(s)
def searchbySparqlPropValue(repo, propnum, pval):

    print("DEBUG: searching item with property ", propnum ," value: ", pval)

    endpoint = 'https://query.wikidata.org/sparql'
    entity_url = 'https://www.wikidata.org/entity/' # must be provided when endpoint is given
    
    query = 'SELECT ?item WHERE {'
    query += ' ?item wdt:'+ propnum + ' "' + pval + '" }'
    #query += ' }'

    print("DEBUG: using endpoint: ", endpoint)

    query_object = sparql.SparqlQuery(endpoint=endpoint, entity_url=entity_url)

    print("DEBUG: executing SPARQL query: ", query)
    
    # Execute the SPARQL query and retrieve the data
    data = query_object.select(query, full_data=True)
    if data is None:
        print("SPARQL failed. query error or login BUG?")
        return None

    # if there are too many other results, might be too ambigious -> cancel?
    print("DEBUG: checking query results.. ")

    qcodes = list()

    accepteditems = list()

    for row in data:
        print("DEBUG: row:", row)
        page_id = str(row['item'])
        
        # error: page_id is a link, not just qcode..
        # Http://www.wikidata.org/entity/Q484179
        # -> strip it
        itemqcode = parseqcodefromwikidatalink(page_id)
        if (isQcode(itemqcode) == False):
            print("not a valid qcode: ", itemqcode)
            continue

        item = getitembyqcode(repo, itemqcode)
        if (item == None):
            continue
        
        # a given property should be used on disambiguation pages?
        if (isDisambiguation(item) == True):
            continue
        
        #print("using qid", itemqcode)
        addtolist(qcodes, itemqcode)

        additemtolist(accepteditems, item)

    if (len(accepteditems) == 0):
        print("did not find item for:", pval)
    return accepteditems
    

# note: we need "WbTime" which is not a standard datetime
def getwbdate(year, month=0, day=0):
    if (year != 0 and month != 0 and day != 0):
        #print("DEBUG: setting year, month, day")
        return pywikibot.WbTime(year, month, day)
    elif (year != 0 and month != 0):
        #print("DEBUG: setting year, month")
        return pywikibot.WbTime(year, month)
    else:
        #print("DEBUG: setting year only")
        return pywikibot.WbTime(year)

# pywikibot/wikidata expects specific type
def getwbquantity(repo, amount, unit):
    
    # needs unit item so find it by qid
    unititem = pywikibot.ItemPage(repo, unit) 
    
    # pywikibot.WbQuantity(amount, unit=None, error=None, site=None)
    return pywikibot.WbQuantity(amount, unit=unititem)

def checkproperties(repo, itemqcode):
    if (len(itemqcode) == 0):
        return False

    itemfound = pywikibot.ItemPage(repo, itemqcode)
    if (itemfound.isRedirectPage() == True):
        return False
    
    dictionary = itemfound.get()

    return True


def isRecordLabel(item):
    instance_of = item.claims.get('P31', [])
    for claim in instance_of:

        qid = claim.getTarget().id
        
        # levymerkki (Q18127)
        if (qid == 'Q18127'):
            return True

        # levy-yhtiö (Q2442401)
        if (qid == 'Q2442401'):
            return True
        
        # itsenäinen levymerkki (Q1542343)
        if (qid == 'Q1542343'):
            return True
        
        # musiikkituotantoyhtiö (Q58318936)
        if (qid == 'Q58318936'):
            return True
        
    return False

def isStudioItem(item):
    instance_of = item.claims.get('P31', [])
    for claim in instance_of:

        qid = claim.getTarget().id
        
        # äänitysstudio (Q746369)
        if (qid == 'Q746369'):
            return True
        
    return False

def getArtistsFromItem(item):
    qlist = list()
    part_of = item.claims.get('P282', [])
    for claim in part_of:
        # avoid duplicates, catch errors
        addtolist(qlist, claim.getTarget().id)
    return qlist

def add_item_link(repo, prop, qcode):
    claim = pywikibot.Claim(repo, prop)
    target = pywikibot.ItemPage(repo, qcode) 
    claim.setTarget(target)
    return claim

def add_item_value(repo, prop, value):
    claim = pywikibot.Claim(repo, prop)
    claim.setTarget(value)
    return claim

# qualifier needs a property type and value
def add_item_qualifier(repo, qprop, qtarget):

    q_claim = pywikibot.Claim(repo, qprop, is_reference=False, is_qualifier=True)
    q_claim.setTarget(qtarget)
    return q_claim

# todo: other possible parameters,
# also set date of access ?
def add_item_source_url(repo, sourceurl):
    
    if (sourceurl == ""):
        return None

    prop = 'P854' # source-url
   
    u_claim = pywikibot.Claim(repo, prop, is_reference=True, is_qualifier=False)
    u_claim.setTarget(sourceurl)
    return u_claim

    # todo: other sources to use? -> must have other related properties and qualifiers..



# TODO: move parsing and finding qcodes to before starting this,
# 

def add_label_properties(repo, wditem, final):
    
    # instance of
    if not 'P31' in wditem.claims:
        
        print("Adding claim: instance of, ", final.instancetype)
        claim = pywikibot.Claim(repo, 'P31')
        target = pywikibot.ItemPage(repo, final.instancetype)
        claim.setTarget(target)
        wditem.addClaim(claim)#, summary='Adding 1 claim')

    # valtio (P17)
    
    # can we add all at once this way?
    # no, not supported..
    #vclaimlist = []
    
    # discogs label
    if not 'P1955' in wditem.claims:
        if "discogs" in commands:
            discogs = commands["discogs"]
            
            print("Adding claim: discogs label")
            vclaim = add_item_value(repo, 'P1955', discogs)
            wditem.addClaim(vclaim)#, summary='Adding 1 claim')
            #vclaimlist.append(vclaim)

    # metal archives label
    if not 'P8166' in wditem.claims:
        if "metalarchives" in commands:
            metalarc = commands["metalarchives"]
            
            print("Adding claim: metal archives label")
            vclaim = add_item_value(repo, 'P8166', metalarc)
            wditem.addClaim(vclaim)#, summary='Adding 1 claim')
            #vclaimlist.append(vclaim)

    # levymerkin MusicBrainz-tunniste (P966)
    if not 'P966' in wditem.claims:
        if "mbzlabel" in commands:
            mblabel = commands["mbzlabel"]
            
            print("Adding claim: musicbrainz label")
            vclaim = add_item_value(repo, 'P966', mblabel)
            wditem.addClaim(vclaim)#, summary='Adding 1 claim')
            #vclaimlist.append(vclaim)

    #wditem.addClaim(vclaimlist)#, summary='Adding claims')



# find wikidata items for different fields before starting writing to wikidata
#
def recordstoparams(repo, commands):
    final = FinalParams()

    # assume by default
    final.instancetype = 'Q18127' # record label

    final.labelname = commands["muslabel"]
    
    ## muslabelqid
    if "muslabelqid" in commands:
        final.muslabelqid = commands["muslabelqid"]
        
    sourceurl = ""
    if "source" in commands and sourceurl == "":
        sourceurl = commands['source']
    
    if (sourceurl != ""):
        final.sourceurl = sourceurl

    return final

def create_muslabel_item(repo, labelname):

    if (labelname == None or labelname == ""):
        return None

    mus_desc_en = "record label"
    mus_desc_fi = "levymerkki"
    mus_desc_sv = "skivbolag"
    mus_desc_fr = "label"

    data = {"labels": {"en": labelname, "fi": labelname, "sv": labelname, "fr": labelname, "mul": labelname},
    "descriptions": {"en": mus_desc_en, "sv": mus_desc_sv, "fr": mus_desc_fr}}


    print('Creating a new record label item for', labelname)

    #create item
    newitem = pywikibot.ItemPage(repo, None)
    
    newitem.editEntity(data, summary=u'Edited item: set labels, descriptions')

    # reload, ensure it is created
    # can we skip this and leave to later?
    newitem.get()
    return newitem

# check there is at least mul label if fr/sv/en/fi is missing:
# label could be copied but reduction in copies might be better
def check_and_add_labels(item, title):

    modifiedItem = False

    # try to use label from wikidata by one of supported languages:
    # try to prioritize
    wdtitle = ""
    if (wdtitle == "" or wdtitle == None):
        print("no label given, trying english")
        wdtitle = getlabelbylangfromitem(item, 'en')
    if (wdtitle == "" or wdtitle == None):
        print("no label given, trying finnish")
        wdtitle = getlabelbylangfromitem(item, 'fi')
    if (wdtitle == "" or wdtitle == None):
        print("no label given, trying mul")
        wdtitle = getlabelbylangfromitem(item, 'mul')

    if (wdtitle == "" or wdtitle == None):
        print("no label given, trying alternates")
        supportedLangs = "sv", "fr", "it", "de"
        wdtitle = getlabelbyanylangfromitem(item, supportedLangs)
        

    # if label is not found in wikidata but we have a finna-record:
    # try to set label with title from record instead

    if ((wdtitle == "" or wdtitle == None) and title != ""):
        print("no label found for item, using record label title", title)
        wdtitle = title

    if (wdtitle == "" or wdtitle == None):
        print("no label found for item")
        return False


    #if "fi" in item.labels:
    #    label = item.labels["fi"]
    #    if (label != wtitle):
            # finnish label does not match -> wrong item?
    #        return False;
        
    # finnish label is not set -> don't modify (avoid mistakes)
    #if "fi" not in item.labels:
    #    return False;

    # start with supported languages
    copy_labels = {}
    #supportedLabels = "en", "fi", "sv", "fr", "it", "de", "es", "pt", "nl", "da", "nb", "nn", "et", "pl"
    supportedLangs = "en", "fi", "mul"
    for lang in supportedLangs:
        if lang not in item.labels:
            # example: "fi": "Virtanen"
            copy_labels[lang] = wdtitle
    if (len(copy_labels) > 0):
        item.editLabels(labels=copy_labels, summary="Adding missing labels.")
        modifiedItem = True

    if (modifiedItem == True):
        item.get()
    return modifiedItem

# traditional wikibot method
def add_muslabel_wikibot(commands):

    wdsite = pywikibot.Site('wikidata', 'wikidata')
    wdsite.login()

    repo = wdsite.data_repository()

    print('parsing commands...')

    # parse finna items to qcodes, lookups by asteri-id or name(s),
    # use commandline parameters if given
    final = recordstoparams(repo, commands)

    print('preparing item...')

    if (final.muslabelqid != None):
        muslabel_item = getitembyqcode(repo, final.muslabelqid)
        if (isRecordLabel(muslabel_item) == False):
            print('WARN: qid is not for record label', final.muslabelqid)
            return None
        
        check_and_add_labels(muslabel_item, final.labelname)
    else:
        # create new item by given name:
        # add description with artist and year
        #
        muslabel_item = create_album_item(repo, final, artistlabel)
    
        
    if (muslabel_item == None):
        print('WARN: could not get record label item')
        return None

    # only add given properties
    print('Adding properties...')
    add_label_properties(repo, muslabel_item, final)

    nid = muslabel_item.getID()
    print('All done', nid)
    return nid

# try to prepare all in json to upload via api-call
def add_muslabel_api(commands):

    wdsite = pywikibot.Site('wikidata', 'wikidata')
    wdsite.login()

    repo = wdsite.data_repository()

    print('parsing commands...')

    # parse finna items to qcodes, lookups by asteri-id or name(s),
    # use commandline parameters if given
    final = recordstoparams(repo, commands)

    print('preparing claims...')
    
    #json_data = create_claims(wdsite, final)
    json_data = create_claims(repo, final)

    print('preparing edit...')

    add_mediaitem_payload(wdsite, final, json_data)

    print('all done')


# used when batching claims
def get_labels_for_item(labelname):
    
    labels = {}
    
    labels['mul'] = {'language': 'mul', 'value': labelname}
    labels['fi'] = {'language': 'fi', 'value': labelname}
    labels['en'] = {'language': 'en', 'value': labelname}
    #labels['fr'] = {'language': 'fr', 'value': labelname}
    #labels['sv'] = {'language': 'sv', 'value': labelname}
    
    # labels[title.lang] = {'language': title.lang, 'value': title.text}
    # labels[summary.lang] = {'language': summary.lang, 'value': summary.text}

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

# used to make batch of claims
def create_claims(site, final):

    claims = []
    
    claim = create_claim_item(site, 'P31', 'Q18127')
    claims.append(claim)
    
    # year


    # valtio
    #claim = create_claim_item(site, 'P17', '')
    #claims.append(claim)

    if "metalarchives" in commands:
        mclaim = create_claim_value(site, 'P8166', commands["metalarchives"])
        claims.append(mclaim)

    if "discogs" in commands:
        dclaim = create_claim_value(site, 'P1955', commands["discogs"])
        claims.append(dclaim)

    if "mbzlabel" in commands:
        mbclaim = create_claim_value(site, 'P966', commands["mbzlabel"])
        claims.append(mbclaim)


    json_claims = []
    for claim in claims:
        if claim:
            claim = claim.toJSON()
            json_claims.append(claim)

    # labels for item
    labels = get_labels_for_item(final.labelname)

    ret = {
        'labels': labels,
        'claims': json_claims
    }

    return ret
    

#def get_token():
    # action=query&meta=tokens

# TODO: can we use this in wikidata?
# Edit Wikimedia Commons mediaitem using wbeditentity
#def edit_mediaitem(site, page_title, data):
def add_mediaitem_payload(site, final, data):
    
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


# todo: alternate method to search qid by label
#def searchlabel():
    # curl -s -G 'https://www.wikidata.org/w/api.php' -H "User-Agent: $UA" --data-urlencode 'action=wbsearchentities' --data-urlencode 'search=Einstein' --data-urlencode 'language=en' --data-urlencode 'type=item' --data-urlencode 'format=json' --data-urlencode 'formatversion=2' 
    
    # curl -s -G 'https://query.wikidata.org/sparql' -H "User-Agent: $UA" -H 'Accept: application/sparql-results+json' --data-urlencode "query=PREFIX wd: <http://www.wikidata.org/entity/> PREFIX rdfs:<http://www.w3.org/2000/01/rdf-schema#> SELECT ?item ?label WHERE { VALUES ?item { $VALUES } ?item rdfs:label ?label . FILTER(LANG(?label)='en') }"
    
    #SELECT ?item ?label WHERE {
    #VALUES ?item { wd:Q16834800 wd:Q937 wd:Q901448 wd:Q1309274
    #               wd:Q26854017 wd:Q1892 wd:Q28739649 }
    #?item rdfs:label ?label. FILTER(LANG(?label) = "en") }
    

# main()

support_args = [
                "muslabel",
                "muslabelqid",
                # year
                # country
                "discogs",
                "metalarchives",
                "mbzlabel",
                "finnaid",
                "source"]

# TODO: check name to qcode mapping validity while parsing?
#
def parse_command_pars(argv):
    commands = dict()
    # something like this
    for arg in argv:
        ix = arg.find("=")
        if (ix < 0):
            continue
        key = arg[:ix]
        val = arg[ix+1:]
        if key in commands:
            print("WARN: duplicate arg:", key)
            exit()
        if key not in support_args:
            print("WARN: unsupported arg:", key)
            exit()
        if (key not in commands and key in support_args):

            #if (val[0] == '"' and val[len(val)-1] == '"'):
            #    val = val[1:len(val)-1]

            val = val.replace('"', "") # remove double quotes from command line
            commands[key] = val
            
        #if (key == "artist"):
        #    if (getartistqcode(commands["artist"]) == ""):
        #        print("WARN: no qcode for artist", commands["artist"])
        #        exit()
        # switch to sparql
        #if (key == "muslabel"):
        #    if (getpublisherqcode(commands["muslabel"]) == ""):
        #        print("WARN: no qcode for label", commands["muslabel"])
        #        exit()
        # switch to sparql
        #if (key == "genre"):
        #    if (getgenreqcode(commands["genre"]) == ""):
        #        print("WARN: no qcode for genre", commands["genre"])
        #        exit()
        if (key == "type"):
            if (gettypeqcode(commands) == ""):
                print("WARN: no qcode for type", commands["type"])
                exit()

    return commands

## main()
if __name__ == "__main__":
    
    if (len(sys.argv) < 2):
        print("no command given")
        exit()
        
    commands = parse_command_pars(sys.argv)
    print("DEBUG: commands", str(commands))

    confirmation = pywikibot.input_choice(
        "Do you want to continue with the edits?",
        [('Yes', 'y'), ('No', 'n')],
        default='n'
    )

    if confirmation == 'n':
        print("Operation cancelled.")
        exit()
    
    #add_muslabel_wikibot(commands)
    add_muslabel_api(commands)
    print("all done")
        

