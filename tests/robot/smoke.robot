*** Settings ***
Documentation     ManinaLibrary end to end with a fake phone and a local mock of the Manina API.
Library           MockManinaAPI.py
Library           AppiumLibrary.py
Library           ManinaLibrary
Suite Setup       Start Mock API
Suite Teardown    Stop Mock API
Test Setup        Open Application    http://127.0.0.1:4723    platformName=Android

*** Test Cases ***
Click By Description
    ${x}    ${y} =    Manina Click    blue Login button
    Should Be Equal As Integers    ${x}    540
    Taps Should Be    (540, 1200)

Locate Returns On Screen And Position
    ${on}    ${x}    ${y} =    Manina Locate    cart icon
    Should Be True    ${on}
    Should Be Equal As Integers    ${y}    1200
    ${on}    ${x}    ${y} =    Manina Locate    missing banner
    Should Not Be True    ${on}

Element Should Be Visible
    Manina Element Should Be Visible    Welcome banner
    Run Keyword And Expect Error    Manina did not find "missing banner"*
    ...    Manina Element Should Be Visible    missing banner

Click Fails On Absent Element
    Run Keyword And Expect Error    Manina did not find*    Manina Click    missing button    timeout=0.5

Act Until Done
    ${answer} =    Manina Act    Check that Wi-Fi is on
    Should Be Equal    ${answer}    Wi-Fi is on
    Taps Should Be    (540, 1200)
