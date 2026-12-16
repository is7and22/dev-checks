@PJ-UC02
Feature: 加成員

  Scenario: 小美把陳顧問加進來
    Given 陳顧問有帳號

  @R-106
  Scenario: 不是成員查不到
    Given 陳顧問不是成員

  Scenario Outline: 角色值
    Given 角色 <角色>

    @PJ-UC10
    Examples:
      | 角色 |
      | PM |
