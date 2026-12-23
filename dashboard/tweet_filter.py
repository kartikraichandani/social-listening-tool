"""
Tweet Filtering for Chhattisgarh
Filters tweets to only show Chhattisgarh-related content
"""

def filter_chhattisgarh_tweets(tweets):
    """
    Filter tweets to only include Chhattisgarh-related content
    
    Args:
        tweets: QuerySet or list of Tweet objects
        
    Returns:
        list: Tweets mentioning Chhattisgarh or from Chhattisgarh accounts
    """
    # Chhattisgarh keywords to search in tweets
    chhattisgarh_keywords = [
        'chhattisgarh', 'chattisgarh', 'chhatisgarh',
        'raipur', 'bhilai', 'durg', 'bilaspur', 'korba',
        'raigarh', 'rajnandgaon', 'jagdalpur', 'bastar',
        'c.g.', 'c.g', 'cg state'
    ]
    
    # Chhattisgarh-related Twitter accounts (comprehensive list)
    chhattisgarh_accounts = [
        'incchhattisgarh', 'cgvoice00777', 'chhattisgarhcmo', 'zeemp_chhattisgarh',
        'dprchhatisgarh', 'governorcg', 'news18cg', 'durgdist', 'korbadist',
        'bastardist', 'dhamtaridist', 'janjgirdist', 'surgujadist', 'narayanpurdist',
        'balod', 'bemetarap', 'bemetaradist', 'kabirdhamdist', 'mungelidist',
        'balrampurpolice', 'dmbalrampur', 'balrampurdist', 'jashpurdist',
        'districtbijapur', 'ddnewsraipur', 'bjp4cgstate', 'news24_mpcg',
        'vishnudeosaifan', 'bhupeshbaghel', 'ts_singheo', 'raipurpolicecg',
        'ibc24news', 'tv27cg', 'cggovt', 'rprpolice', 'raipurdistrict',
        'bilaspurdistrict', 'cghealth', 'cgpolice'
    ]
    
    filtered = []
    for tweet in tweets:
        # Check if from Chhattisgarh account
        username_lower = tweet.username.lower()
        if any(account in username_lower for account in chhattisgarh_accounts):
            filtered.append(tweet)
            continue
        
        # Check if tweet text mentions Chhattisgarh
        text_lower = tweet.text.lower()
        if any(keyword in text_lower for keyword in chhattisgarh_keywords):
            filtered.append(tweet)
    
    return filtered
