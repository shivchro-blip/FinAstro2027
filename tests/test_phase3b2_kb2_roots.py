from tools.phase3b2_kb2_roots import contacts

def test_waxing_whole_sign_opposition():
    assert contacts(29,181,30)==[True,False]
    assert contacts(0,181,30)==[False,False]

def test_jupiter_aspects_and_wrap():
    assert contacts(1,10,241)==[False,True]
    assert contacts(1,10,1)==[False,False]
