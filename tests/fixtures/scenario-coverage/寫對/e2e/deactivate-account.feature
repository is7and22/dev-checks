@XX-UC02
Feature: 停用帳號

  @XX-UC02-main @slow
  Scenario: 平台管理者停用別人
    Given 平台管理者 qa-admin 登入

  @XX-UC02-1a
  Scenario: 列表是空的
    Given 沒有其他帳號

  @XX-UC02-2a
  Scenario: 要停用自己
    Given 平台管理者 qa-admin 登入

  @XX-UC02-2b @XX-UC02-3a
  Rule: 最後一位平台管理者不能停用

    Scenario: 停用最後一位平台管理者
      Given 只有 qa-admin 是平台管理者

    Scenario Outline: 取消最後一位平台管理者的標記
      Given 只有 <帳號> 是平台管理者

      Examples:
        | 帳號 |
        | qa-pm |
